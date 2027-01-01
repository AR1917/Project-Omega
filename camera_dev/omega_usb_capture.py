"""Project Omega: conservative, opt-in USB RAW capture candidate.

Default execution is a simulator. No firmware changes, camera configuration
writes, camera file deletion, process termination or privilege escalation.
One native camera session per run; a shutter error is never blindly retried.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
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


class CameraBusy(RuntimeError):
    """Readiness could not be established before a shutter attempt."""


class ShutterUncertain(RuntimeError):
    """Native capture may have exposed a frame; never retry automatically."""


class TransferUnavailable(RuntimeError):
    """A known remote object could not be transferred."""


@contextmanager
def camera_process_lock():
    """Serialize native runs across output folders for this local user."""
    path = Path(tempfile.gettempdir()) / f"omega-usb-camera-{os.getuid()}.lock"
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise CameraBusy("Another local camera process owns the USB session") from exc
        yield
    finally:
        os.close(descriptor)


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
        self.capabilities = {}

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
        if not self.initialized or self.camera is None:
            raise ConnectionError("Sony USB session is disconnected")
        try:
            config = self.camera.get_config()
            quality_widget = config.get_child_by_name("imagequality")
            quality = quality_widget.get_value()
        except Exception as exc:
            raise CameraBusy("Camera configuration could not be read") from exc
        self.capabilities = {"imagequality": str(quality), "capture": "unverified_native"}
        if str(quality).upper() != "RAW":
            raise CameraBusy(f"Set image quality to RAW only on the camera (reported {quality!r})")
        # No configuration writes. Physical lens manual focus must be operator-set.

    def discover_capabilities(self) -> dict:
        """Read reported gphoto widgets. Presence does not prove Sony control support."""
        self.ready()
        config = self.camera.get_config()
        reported = {}
        for name in ("imagequality", "iso", "aperture", "shutterspeed"):
            try:
                reported[name] = str(config.get_child_by_name(name).get_value())
            except Exception:
                reported[name] = None
        self.capabilities = {"reported_widgets": reported,
                             "remote_write_verified": False,
                             "live_view_verified": False}
        return self.capabilities.copy()

    def capture(self):
        if not self.initialized:
            raise ConnectionError("Sony USB session is disconnected before shutter")
        try:
            path = self.camera.capture(self.gp.GP_CAPTURE_IMAGE)
        except Exception as exc:
            raise ShutterUncertain("Native shutter result is unknown") from exc
        return RemoteFile(path.folder, path.name)

    def download(self, remote, target):
        if not self.initialized:
            raise TransferUnavailable("Sony USB session disconnected before transfer")
        try:
            file = self.camera.file_get(remote.folder, remote.name, self.gp.GP_FILE_TYPE_NORMAL)
            return write_payload(target, memoryview(file.get_data_and_size()))
        except Exception as exc:
            raise TransferUnavailable("Known remote RAW could not be transferred") from exc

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


def inspect_session(directory: Path) -> dict:
    """Verify the journal and every published file without contacting a camera."""
    state = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if state.get("schema") != 1 or not isinstance(state.get("attempts"), list):
        raise ValueError("Invalid capture manifest schema")
    if not isinstance(state.get("requested_frames"), int) or not 1 <= state["requested_frames"] <= 5:
        raise ValueError("Invalid requested frame count")
    if len(state["attempts"]) > state["requested_frames"]:
        raise ValueError("Capture manifest exceeds requested frame count")
    if state.get("status") in ("complete", "complete_with_cleanup_warning") and len(state["attempts"]) != state["requested_frames"]:
        raise ValueError("Complete capture manifest has missing frames")
    for index, entry in enumerate(state["attempts"], 1):
        if entry.get("index") != index:
            raise ValueError("Capture manifest has an invalid frame order")
        if entry.get("state") not in {"complete", "shutter_pending", "remote_known",
                                      "verified_pending_publish", "unresolved"}:
            raise ValueError("Capture manifest has an unknown frame state")
        if entry["state"] == "complete":
            name = entry.get("local_path")
            if not isinstance(name, str) or Path(name).name != name:
                raise ValueError("Capture manifest has an unsafe local path")
            path = directory / name
            if path.is_symlink() or not path.is_file():
                raise ValueError("Published capture is missing")
            observed = hash_file(path)
            if observed.size != entry.get("bytes") or observed.sha256 != entry.get("sha256"):
                raise ValueError("Published capture failed integrity verification")
    return state


def recover_local_publication(directory: Path) -> dict:
    """Finish a verified local link after a crash, without a USB or shutter call."""
    with camera_process_lock():
        state = inspect_session(directory)
        pending = [entry for entry in state["attempts"]
                   if entry["state"] == "verified_pending_publish"]
        for entry in pending:
            name = entry.get("local_path")
            transfers = entry.get("transfer_attempts") or []
            if not isinstance(name, str) or Path(name).name != name or not transfers:
                raise ValueError("Unsafe local recovery path")
            part_name = transfers[-1].get("staged_path")
            if not isinstance(part_name, str) or Path(part_name).name != part_name:
                raise ValueError("Unsafe staged recovery path")
            part, final = directory / part_name, directory / name
            if part.is_symlink() or not part.is_file():
                raise ValueError("Verified staging file is missing")
            observed = hash_file(part)
            if observed.size != entry.get("bytes") or observed.sha256 != entry.get("sha256"):
                raise ValueError("Verified staging file changed")
            if not final.exists() and not final.is_symlink():
                os.link(part, final)
                sync_directory(directory)
            if final.is_symlink() or hash_file(final) != observed:
                raise ValueError("Published file conflicts with verified staging")
            entry["state"] = "complete"
            transfers[-1]["state"] = "published"
            save_manifest(directory, state)
        if (pending and len(state["attempts"]) == state["requested_frames"]
                and all(entry["state"] == "complete" for entry in state["attempts"])):
            state["status"] = "complete_with_cleanup_warning" if state.get("cleanup_error") else "complete"
            save_manifest(directory, state)
        return inspect_session(directory)


def run(camera: Camera, output: Path, *, frames=5, interval=10.0,
        validator=validate_raw, monotonic=time.monotonic, sleep=time.sleep,
        max_session_seconds=300.0) -> Path:
    if not math.isfinite(max_session_seconds) or max_session_seconds <= 0:
        raise ValueError("Session deadline must be positive and finite")
    if camera.evidence == Simulator.evidence:
        return _run_unlocked(camera, output, frames=frames, interval=interval,
                             validator=validator, monotonic=monotonic, sleep=sleep,
                             max_session_seconds=max_session_seconds)
    with camera_process_lock():
        return _run_unlocked(camera, output, frames=frames, interval=interval,
                             validator=validator, monotonic=monotonic, sleep=sleep,
                             max_session_seconds=max_session_seconds)


def _run_unlocked(camera: Camera, output: Path, *, frames, interval,
                  validator, monotonic, sleep, max_session_seconds) -> Path:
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
        state_before = inspect_session(previous)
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
    deadline = monotonic() + max_session_seconds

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
            if monotonic() >= deadline:
                raise TimeoutError("Session deadline expired before shutter")
            if camera.evidence != Simulator.evidence:
                camera.ready()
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
                kind = ("shutter_uncertain" if isinstance(exc, ShutterUncertain)
                        else "transfer_unavailable" if isinstance(exc, TransferUnavailable)
                        else "shutter_or_file_uncertain" if entry["state"] == "shutter_pending"
                        else "verification_or_publication_failed")
                entry.update(state="unresolved", error=str(exc), failure_kind=kind)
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


def diagnose_readonly(camera: Camera) -> dict:
    """Run a read-only USB session check without ever invoking capture()."""
    opened = False
    report = {
        "evidence": getattr(camera, "evidence", "unknown"),
        "opened": False,
        "ready": False,
        "capabilities": None,
        "error": None,
        "shutter_operations": 0,
    }
    try:
        camera.open()
        opened = True
        report["opened"] = True
        camera.ready()
        report["ready"] = True
        cap_fn = getattr(camera, "capabilities", None)
        if callable(cap_fn):
            report["capabilities"] = cap_fn()
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if opened:
            try:
                camera.close()
            except Exception as exc:
                report["cleanup_error"] = str(exc)
    return report


def recover_interrupted_session(directory: Path) -> dict:
    """Recover verified_pending_publish entries and flag incomplete shutter entries."""
    manifest_path = directory / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest.json in {directory}")
    state = json.loads(manifest_path.read_text())
    recovered = []
    unresolved = []
    for entry in state.get("attempts", []):
        if entry.get("state") == "verified_pending_publish":
            part = directory / f"{entry['local_path']}.part"
            final = directory / entry["local_path"]
            if final.exists():
                observed = hash_file(final)
                if observed.sha256 == entry.get("sha256") and observed.size == entry.get("bytes"):
                    entry["state"] = "complete"
                    recovered.append(entry["local_path"])
                    if part.exists():
                        part.unlink()
                    continue
            if part.exists():
                observed = hash_file(part)
                if observed.sha256 == entry.get("sha256") and observed.size == entry.get("bytes"):
                    os.link(part, final)
                    sync_directory(directory)
                    entry["state"] = "complete"
                    part.unlink()
                    sync_directory(directory)
                    recovered.append(entry["local_path"])
                    continue
            entry["state"] = "unresolved"
            entry["failure_kind"] = "recovery_missing_or_corrupt_part"
            unresolved.append(entry.get("index"))
        elif entry.get("state") in ("shutter_pending", "captured_pending_transfer"):
            entry["failed_from"] = entry["state"]
            entry["state"] = "unresolved"
            entry["failure_kind"] = "interrupted_before_verification"
            unresolved.append(entry.get("index"))
    save_manifest(directory, state)
    return {"recovered": recovered, "unresolved": unresolved, "status": state.get("status")}


def verify_session_manifest(directory: Path) -> list[str]:
    """Validate manifest schema, duplicate SHA-256s, and published file hashes."""
    errors = []
    manifest_path = directory / "manifest.json"
    if not manifest_path.exists():
        return [f"Missing manifest.json in {directory}"]
    state = json.loads(manifest_path.read_text())
    if "attempts" not in state or not isinstance(state["attempts"], list):
        return ["Manifest missing 'attempts' list"]
    seen_hashes = set()
    for entry in state["attempts"]:
        if entry.get("state") != "complete":
            continue
        local_name = entry.get("local_path")
        expected_sha = entry.get("sha256")
        expected_bytes = entry.get("bytes")
        if not local_name or not expected_sha:
            errors.append(f"Attempt {entry.get('index')} missing local_path or sha256")
            continue
        if expected_sha in seen_hashes:
            errors.append(f"Duplicate SHA-256 detected in manifest: {expected_sha}")
        seen_hashes.add(expected_sha)
        target = directory / local_name
        if not target.exists():
            errors.append(f"Missing published file: {local_name}")
            continue
        observed = hash_file(target)
        if observed.sha256 != expected_sha or observed.size != expected_bytes:
            errors.append(f"Hash/size mismatch for {local_name}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--frames", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--interval", type=float, default=10)
    parser.add_argument("--live", action="store_true", help="Explicitly opt into actual shutter operations")
    parser.add_argument("--confirm-manual-focus-raw", action="store_true",
                        help="Confirm physical lens is MF, camera is RAW only and PC Remote")
    parser.add_argument("--diagnose-readonly", action="store_true",
                        help="Run read-only connection/readiness check without firing shutter")
    args = parser.parse_args(argv)
    if args.diagnose_readonly:
        if args.live:
            try:
                import gphoto2  # noqa: F401
            except ImportError as exc:
                parser.error(f"Missing optional Mac live dependencies: {exc}")
            camera = SonyGPhoto()
        else:
            camera = Simulator()
        rep = diagnose_readonly(camera)
        print(json.dumps(rep, indent=2))
        return 0 if rep["ready"] and rep["error"] is None else 1
    if args.output is None:
        parser.error("--output is required unless --diagnose-readonly is set")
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
