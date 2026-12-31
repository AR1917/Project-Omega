"""Project Omega: conservative, opt-in USB RAW capture candidate.

Default execution is a simulator. No firmware changes, camera configuration
writes, camera file deletion, process termination or privilege escalation.
One native camera session per run; a shutter error is never blindly retried.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
import shutil
import sys
import tempfile
import time
from typing import Protocol


@dataclass(frozen=True)
class RemoteFile:
    folder: str
    name: str


@dataclass(frozen=True)
class Transfer:
    size: int
    sha256: str  # Hash of received bytes, NOT a camera-side checksum.


class Camera(Protocol):
    evidence: str

    def open(self) -> None: ...
    def ready(self) -> None: ...
    def capture(self) -> RemoteFile: ...
    def download(self, remote: RemoteFile, target: Path) -> Transfer: ...
    def close(self) -> None: ...


def hash_file(path: Path) -> Transfer:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
            size += len(block)
    return Transfer(size, digest.hexdigest())


def write_payload(target: Path, payload: bytes | memoryview) -> Transfer:
    received = Transfer(len(payload), hashlib.sha256(payload).hexdigest())
    with target.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return received


def sync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save_manifest(directory: Path, state: dict) -> None:
    # A crash leaves either the preceding complete checkpoint or the new one.
    tmp = directory / "manifest.json.next"
    with tmp.open("w", encoding="utf-8") as stream:
        json.dump(state, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, directory / "manifest.json")
    sync_directory(directory)


def valid_remote(remote: RemoteFile) -> bool:
    return (bool(remote.folder) and remote.folder.startswith("/")
            and bool(remote.name) and remote.name.isascii()
            and not any(c in remote.name for c in "/\\\x00\r\n")
            and remote.name.lower().endswith(".arw")
            and remote.name not in (".", ".."))


def validate_raw(path: Path) -> dict:
    """Read original bytes with LibRaw; reject unexpected dimensions."""
    import rawpy
    with rawpy.imread(str(path)) as raw:
        dimensions = (raw.sizes.width, raw.sizes.height)
        # Materialize the visible mosaic to ensure the image is decodable.
        mosaic = raw.raw_image_visible
        if dimensions != (6000, 4000) or mosaic.shape != (4000, 6000):
            raise ValueError(f"Unexpected full-frame RAW geometry: {dimensions}, {mosaic.shape}")
    return {"width": dimensions[0], "height": dimensions[1], "decoder": "rawpy"}


class SonyGPhoto:
    """Optional native Python wrapper; not physically validated by this build."""
    evidence = "hardware_unvalidated_native_backend"

    def __init__(self):
        self.camera = None
        self.gp = None
        self.initialized = False

    def open(self):
        import gphoto2 as gp
        self.gp = gp
        cameras = list(gp.Camera.autodetect())
        if len(cameras) != 1 or "ILCE-7M2 (Control)" not in cameras[0][0]:
            raise RuntimeError(f"Expected exactly one Sony ILCE-7M2 in PC Remote mode; detected {len(cameras)} camera(s)")
        self.camera = gp.Camera()
        try:
            self.camera.init()
            self.initialized = True
        except BaseException:
            # Never reuse a failed native handle.
            self.camera = None
            raise

    def ready(self):
        config = self.camera.get_config()
        quality = config.get_child_by_name("imagequality").get_value()
        if str(quality).upper() != "RAW":
            raise RuntimeError(f"Set image quality to RAW only on the camera (reported {quality!r})")
        # No configuration writes. Physical lens manual focus must be operator-set.

    def capture(self):
        path = self.camera.capture(self.gp.GP_CAPTURE_IMAGE)
        return RemoteFile(path.folder, path.name)

    def download(self, remote, target):
        file = self.camera.file_get(remote.folder, remote.name, self.gp.GP_FILE_TYPE_NORMAL)
        return write_payload(target, memoryview(file.get_data_and_size()))

    def close(self):
        try:
            if self.initialized:
                self.camera.exit()
        finally:
            self.initialized = False
            self.camera = None


class Simulator:
    evidence = "simulation_only_not_real_raw"

    def __init__(self, clock=time.sleep, fail_at=None):
        self.sleep = clock
        self.fail_at = fail_at
        self.opened = False
        self.shutters = 0
        self.opens = 0
        self.closes = 0

    def open(self):
        self.opens += 1
        self.opened = True

    def ready(self):
        if not self.opened:
            raise RuntimeError("not connected")

    def capture(self):
        self.shutters += 1
        self.sleep(0.2)
        if self.fail_at == self.shutters:
            raise TimeoutError("simulated ambiguous shutter timeout")
        return RemoteFile("/", f"SIM_{self.shutters:03d}.ARW")

    def download(self, remote, target):
        self.sleep(2.0)
        return write_payload(target, b"OMEGA SIMULATION ONLY\n" + remote.name.encode())

    def close(self):
        self.opened = False
        self.closes += 1


def validate_simulated(path: Path) -> dict:
    if not path.read_bytes().startswith(b"OMEGA SIMULATION ONLY\n"):
        raise ValueError("Invalid simulated payload")
    return {"simulation": True, "real_raw": False}


def run(camera: Camera, output: Path, *, frames=5, interval=10.0,
        validator=validate_raw, monotonic=time.monotonic, sleep=time.sleep) -> Path:
    """Serial bounded run, with a new private directory and durable journal.

    A setup failure can be retried before any shutter. Once a capture is
    attempted, failure stops the run. Only downloading the SAME known file
    can be retried within the same session. Never trigger replacement frames.
    """
    if type(frames) is not int or not 1 <= frames <= 5:
        raise ValueError("frames must be an integer from 1 to 5")
    if not math.isfinite(interval) or interval < 10:
        raise ValueError("interval must be at least 10 seconds")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    previous_sessions = output.glob("omega-usb-*") if camera.evidence != Simulator.evidence else ()
    for previous in previous_sessions:
        if not previous.is_dir():
            continue
        journal = previous / "manifest.json"
        if not journal.exists():
            raise RuntimeError(f"Unresolved capture journal: {previous}")
        state_before = json.loads(journal.read_text(encoding="utf-8"))
        if any(entry["state"] != "complete" for entry in state_before["attempts"]):
            raise RuntimeError(f"Reconcile unresolved capture before another run: {previous}")
    directory = Path(tempfile.mkdtemp(prefix="omega-usb-", dir=output))
    if shutil.disk_usage(directory).free < frames * 100 * 1024 * 1024:
        raise OSError("Insufficient free space for conservative RAW staging")
    state = {"schema": 1, "evidence": camera.evidence, "requested_frames": frames,
             "interval_seconds": interval, "status": "setup", "attempts": [],
             "setup_errors": [], "cleanup_error": None}
    save_manifest(directory, state)
    opened = False

    try:
        for attempt in range(3):
            try:
                camera.open()
                opened = True
                camera.ready()
                break
            except Exception as exc:
                state["setup_errors"].append(str(exc))
                if opened:
                    try:
                        camera.close()
                    except Exception as close_exc:
                        raise RuntimeError("Setup cleanup failed; refusing to reconnect") from close_exc
                    finally:
                        opened = False
                save_manifest(directory, state)
                if attempt == 2:
                    raise
                sleep(1.0 * 2**attempt)
        state["status"] = "capturing"
        save_manifest(directory, state)

        for index in range(1, frames + 1):
            # Journal BEFORE shutter; a crash here is unresolved, never resumed.
            entry = {"index": index, "state": "shutter_pending", "remote": None,
                     "transfer_attempts": [], "sha256": None}
            state["attempts"].append(entry)
            save_manifest(directory, state)
            started = monotonic()
            try:
                remote = camera.capture()
                entry["remote"] = asdict(remote)
                entry["state"] = "remote_known"
                save_manifest(directory, state)
                if not valid_remote(remote):
                    raise ValueError("Camera returned an unexpected path or non-ARW file; no replacement shutter")
                # Prevent accidental overwrites even if Sony reuses remote names.
                suffix = ".sim" if camera.evidence == Simulator.evidence else ".ARW"
                final = directory / f"frame-{index:02d}{suffix}"
                for transfer_attempt in range(1, 3):
                    part = directory / f"frame-{index:02d}.attempt-{transfer_attempt}.part{suffix}"
                    record = {"staged_path": part.name, "state": "pending"}
                    entry["transfer_attempts"].append(record)
                    save_manifest(directory, state)
                    try:
                        received = camera.download(remote, part)
                    except Exception as exc:
                        record.update(state="download_failed", error=str(exc))
                        save_manifest(directory, state)
                        if transfer_attempt == 2:
                            raise
                        sleep(2.0)
                        continue
                    # Verification failures are not retried; retain evidence.
                    observed = hash_file(part)
                    if observed.size <= 0 or observed != received:
                        raise ValueError("Staged file differs from received payload")
                    geometry = validator(part)
                    record.update(state="verified", bytes=observed.size, sha256=observed.sha256)
                    entry.update(state="verified_pending_publish", local_path=final.name,
                                 sha256=observed.sha256, bytes=observed.size, validation=geometry)
                    save_manifest(directory, state)
                    # Atomic no-overwrite publication of the exact verified bytes.
                    os.link(part, final)
                    sync_directory(directory)
                    entry["state"] = "complete"
                    record["state"] = "published"
                    entry["duration_seconds"] = round(monotonic() - started, 3)
                    save_manifest(directory, state)
                    part.unlink()
                    sync_directory(directory)
                    break
            except BaseException as exc:
                entry["failed_from"] = entry["state"]
                entry.update(state="unresolved", error=str(exc))
                raise

            if index < frames:
                # Never catch up by firing immediately after a slow transfer.
                elapsed = monotonic() - started
                sleep(max(interval - elapsed, 2.0))
        state["status"] = "complete"
    except BaseException as exc:
        state.update(status="stopped", error=f"{type(exc).__name__}: {exc}")
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
    finally:
        # Preserve capture result separately from driver cleanup.
        try:
            save_manifest(directory, state)
        finally:
            if opened:
                try:
                    camera.close()
                except Exception as exc:
                    state["cleanup_error"] = str(exc)
                    if state["status"] == "complete":
                        state["status"] = "complete_with_cleanup_warning"
            save_manifest(directory, state)
    return directory


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--interval", type=float, default=10)
    parser.add_argument("--live", action="store_true", help="Explicitly opt into actual shutter operations")
    parser.add_argument("--confirm-manual-focus-raw", action="store_true",
                        help="Confirm physical lens is MF, camera is RAW only and PC Remote")
    args = parser.parse_args(argv)
    if args.live and not args.confirm_manual_focus_raw:
        parser.error("Live mode requires --confirm-manual-focus-raw")
    if args.live:
        # Import dependencies BEFORE opening the camera or attempting a shutter.
        try:
            import rawpy  # noqa: F401
            import gphoto2  # noqa: F401
        except ImportError as exc:
            parser.error(f"Missing optional Mac live dependencies: {exc}")
        camera, validator = SonyGPhoto(), validate_raw
    else:
        camera, validator = Simulator(), validate_simulated
    directory = run(camera, args.output, frames=args.frames,
                    interval=args.interval, validator=validator)
    manifest = json.loads((directory / "manifest.json").read_text())
    print(directory)
    print(f"Status: {manifest['status']} | Evidence: {manifest['evidence']}")
    print(f"Completed: {sum(e['state'] == 'complete' for e in manifest['attempts'])}/{args.frames}")
    return 0 if manifest["status"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
