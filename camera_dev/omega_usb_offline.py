"""Offline USB workflow and verified handoff for Project Omega.

These adapters exercise capture decisions without touching camera hardware.
The native Sony backend is deliberately outside this simulation interface.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import time
from typing import Iterable

from .omega_usb_capture import RemoteFile, Simulator, hash_file, run, validate_simulated


@dataclass(frozen=True)
class Preview:
    sequence: int
    timestamp: float
    motion_px: float
    sharpness: float
    valid: bool = True


@dataclass(frozen=True)
class Exposure:
    iso: int
    aperture: float
    shutter_s: float
    compensation_ev: float = 0.0

    def validate(self) -> None:
        if type(self.iso) is not int or not 50 <= self.iso <= 25600:
            raise ValueError("ISO outside simulated camera range")
        if not 1.4 <= self.aperture <= 22 or not math.isfinite(self.aperture):
            raise ValueError("Aperture outside simulated lens range")
        if not 1 / 8000 <= self.shutter_s <= 30 or not math.isfinite(self.shutter_s):
            raise ValueError("Shutter outside simulated camera range")
        if not math.isfinite(self.compensation_ev) or abs(self.compensation_ev) > 5:
            raise ValueError("Exposure compensation outside simulated range")


class OfflineUSBSession(Simulator):
    """Persistent simulated connection with bounded recovery before shutter."""

    def __init__(self, *, movement: Iterable[float] = (),
                 disconnect_before: Iterable[int] = (),
                 transfer_fail_once: Iterable[int] = (),
                 interrupted_shutter: int | None = None,
                 sleep=time.sleep, monotonic=time.monotonic):
        super().__init__(clock=sleep, fail_at=interrupted_shutter)
        self.monotonic = monotonic
        self.movement = tuple(movement)
        self.disconnect_before = set(disconnect_before)
        self.transfer_fail_once = set(transfer_fail_once)
        self.transfer_failed = set()
        self.exposure = Exposure(100, 5.6, 1 / 125)
        self.preview_sequence = 0
        self.reconnections = 0

    def set_exposure(self, value: Exposure) -> None:
        value.validate()
        if not self.opened:
            raise RuntimeError("Camera session is closed")
        self.exposure = value

    def ready(self) -> None:
        super().ready()
        next_frame = self.shutters + 1
        if next_frame in self.disconnect_before:
            self.disconnect_before.remove(next_frame)
            self.opened = False
            raise ConnectionError("Simulated USB disconnect before shutter")

    def recover_before_shutter(self, attempts: int = 2) -> None:
        for _ in range(attempts):
            if not self.opened:
                self.open()
                self.reconnections += 1
            try:
                self.ready()
                return
            except ConnectionError:
                self.close()
        raise ConnectionError("USB readiness did not recover before shutter")

    def live_view(self, count: int) -> Iterable[Preview]:
        if count < 0:
            raise ValueError("Preview count must be nonnegative")
        for _ in range(count):
            self.recover_before_shutter()
            self.preview_sequence += 1
            motion = self.movement[(self.preview_sequence - 1) % len(self.movement)] if self.movement else 0.0
            yield Preview(self.preview_sequence, float(self.preview_sequence) / 10,
                          motion, 1 / (1 + motion))

    def capture(self) -> RemoteFile:
        self.recover_before_shutter()
        return super().capture()

    def download(self, remote: RemoteFile, target: Path):
        frame = int(remote.name.split("_")[1].split(".")[0])
        if frame in self.transfer_fail_once and frame not in self.transfer_failed:
            self.transfer_failed.add(frame)
            target.write_bytes(b"INCOMPLETE SIMULATION")
            raise ConnectionError("Simulated transfer interruption")
        return super().download(remote, target)


def adaptive_frame_count(previews: Iterable[Preview], *, max_frames: int = 5,
                         now: float | None = None, max_age_s: float = 1.0) -> int:
    """Choose a conservative burst length from recent, valid preview evidence."""
    samples = list(previews)
    if not 1 <= max_frames <= 5:
        raise ValueError("Burst limit must be within 1..5")
    if not math.isfinite(max_age_s) or max_age_s <= 0:
        raise ValueError("Preview age limit must be positive and finite")
    if len(samples) < 2 or any(not p.valid or not math.isfinite(p.motion_px)
                               or p.motion_px < 0 for p in samples):
        return 1
    if any(b.sequence <= a.sequence or b.timestamp <= a.timestamp
           for a, b in zip(samples, samples[1:])):
        return 1
    if now is not None and (not math.isfinite(now) or not 0 <= now - samples[-1].timestamp <= max_age_s):
        return 1
    motion = max(p.motion_px for p in samples[-3:])
    return min(max_frames, 5 if motion <= 0.5 else 3 if motion <= 1.5 else 1)


def simulated_burst(output: Path, camera: OfflineUSBSession,
                    exposure: Exposure, previews: int = 3) -> tuple[Path, int]:
    camera.open()
    try:
        camera.set_exposure(exposure)
        count = adaptive_frame_count(camera.live_view(previews))
    finally:
        camera.close()
    folder = run(camera, output, frames=count, validator=validate_simulated,
                 sleep=camera.sleep, monotonic=camera.monotonic)
    return folder, count


def verified_stack_inputs(session: Path) -> list[Path]:
    """Return only complete, byte-verified real ARWs for existing stack import."""
    state = json.loads((session / "manifest.json").read_text(encoding="utf-8"))
    if state["status"] not in ("complete", "complete_with_cleanup_warning"):
        raise ValueError("Capture session is incomplete")
    if state["evidence"] == Simulator.evidence:
        raise ValueError("Simulation payloads are not RAW images")
    paths = []
    for entry in state["attempts"]:
        if entry["state"] != "complete" or entry["validation"].get("decoder") != "rawpy":
            raise ValueError("Unverified RAW entry")
        name = entry["local_path"]
        if Path(name).name != name:
            raise ValueError("RAW path escapes capture session")
        path = session / name
        if path.is_symlink() or path.suffix.lower() != ".arw" or not path.is_file():
            raise ValueError("Missing original ARW")
        observed = hash_file(path)
        if observed.sha256 != entry["sha256"] or observed.size != entry["bytes"]:
            raise ValueError("Original ARW changed after capture")
        paths.append(path)
    if len(paths) < 2:
        raise ValueError("A stack needs at least two verified RAW observations")
    return paths


def import_verified_stack(session: Path, target: Path) -> None:
    from computational.verified_arw import import_raw
    import_raw(verified_stack_inputs(session), target)


def process_verified_stack(session: Path, imported: Path, output: Path, **options) -> dict:
    """Import byte-verified ARWs and invoke the established mosaic stack pipeline."""
    from computational.omega_pipeline import load_verified_mosaics, run_mosaic_pipeline

    import_verified_stack(session, imported)
    manifest_path = imported / "input.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    paths = [imported / item["file"] for item in manifest["frames"]]
    frames, verified_manifest = load_verified_mosaics(paths, manifest_path)
    if manifest_path.read_bytes() != manifest_bytes:
        raise ValueError("Import manifest changed before stacking")
    return run_mosaic_pipeline(
        frames, output, source_records=verified_manifest["frames"],
        manifest_hash=hashlib.sha256(manifest_bytes).hexdigest(),
        white=verified_manifest["frames"][0]["white_level"], **options,
    )
