import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from camera_dev.omega_usb_capture import validate_simulated
from camera_dev.omega_usb_offline import (
    Exposure, OfflineUSBSession, Preview, adaptive_frame_count,
    simulated_burst, verified_stack_inputs,
    process_verified_stack,
)


class OfflineWorkflowTests(unittest.TestCase):
    def camera(self, **kwargs):
        class Clock:
            now = 0.0

            def sleep(self, seconds):
                self.now += seconds

            def monotonic(self):
                return self.now

        clock = Clock()
        return OfflineUSBSession(sleep=clock.sleep, monotonic=clock.monotonic,
                                 **kwargs)

    def test_readiness_reconnects_before_shutter(self):
        camera = self.camera(disconnect_before=[1])
        with tempfile.TemporaryDirectory() as temporary:
            folder, count = simulated_burst(Path(temporary), camera,
                                             Exposure(100, 5.6, 1 / 125))
            state = json.loads((folder / "manifest.json").read_text())
            self.assertEqual(5, count)
            self.assertEqual("complete", state["status"])
            self.assertGreaterEqual(camera.reconnections, 1)
            self.assertEqual(5, camera.shutters)
            self.assertEqual(5, len(list(folder.glob("frame-*.sim"))))

    def test_continuous_preview_and_exposure_validation(self):
        camera = self.camera(movement=[0.2, 0.8, 2.0])
        camera.open()
        samples = list(camera.live_view(7))
        camera.set_exposure(Exposure(400, 8, 1 / 250, -0.3))
        self.assertEqual(list(range(1, 8)), [p.sequence for p in samples])
        self.assertEqual(400, camera.exposure.iso)
        self.assertEqual(1, adaptive_frame_count(samples))
        with self.assertRaises(ValueError):
            camera.set_exposure(Exposure(400, 8, 0))
        camera.close()

    def test_adaptive_burst_rejects_stale_and_high_motion(self):
        stable = [Preview(i, i / 10, 0.1, 0.9) for i in range(1, 4)]
        self.assertEqual(5, adaptive_frame_count(stable))
        self.assertEqual(3, adaptive_frame_count([*stable[:2], Preview(3, 0.3, 1, 0.5)]))
        self.assertEqual(1, adaptive_frame_count([stable[0], stable[0]]))
        self.assertEqual(1, adaptive_frame_count(stable, now=2.0))
        self.assertEqual(5, adaptive_frame_count(stable, now=0.4))

    def test_transfer_failure_retries_object_and_preserves_partial(self):
        camera = self.camera(transfer_fail_once=[1])
        with tempfile.TemporaryDirectory() as temporary:
            folder, _ = simulated_burst(Path(temporary), camera,
                                         Exposure(100, 5.6, 1 / 125), previews=1)
            state = json.loads((folder / "manifest.json").read_text())
            self.assertEqual("complete", state["status"])
            self.assertEqual(1, camera.shutters)
            self.assertEqual(2, len(state["attempts"][0]["transfer_attempts"]))
            self.assertEqual(b"INCOMPLETE SIMULATION",
                             (folder / "frame-01.attempt-1.part.sim").read_bytes())

    def test_ambiguous_shutter_never_replaced(self):
        camera = self.camera(interrupted_shutter=1)
        with tempfile.TemporaryDirectory() as temporary:
            folder, _ = simulated_burst(Path(temporary), camera,
                                         Exposure(100, 5.6, 1 / 125))
            state = json.loads((folder / "manifest.json").read_text())
            self.assertEqual("stopped", state["status"])
            self.assertEqual(1, camera.shutters)
            self.assertEqual("unresolved", state["attempts"][0]["state"])

    def test_stack_handoff_checks_original_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            paths = []
            attempts = []
            for index in (1, 2):
                path = folder / f"frame-{index:02d}.ARW"
                path.write_bytes(f"RAW FIXTURE {index}".encode())
                paths.append(path)
                attempts.append(dict(state="complete", local_path=path.name,
                                     sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                     bytes=path.stat().st_size,
                                     validation={"decoder": "rawpy"}))
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps(dict(status="complete",
                                                evidence="hardware_unvalidated_native_backend",
                                                attempts=attempts)))
            self.assertEqual(paths, verified_stack_inputs(folder))
            attempts[0]["local_path"] = "../outside.ARW"
            manifest.write_text(json.dumps(dict(status="complete", evidence="real",
                                                attempts=attempts)))
            with self.assertRaisesRegex(ValueError, "escapes"):
                verified_stack_inputs(folder)
            attempts[0]["local_path"] = paths[0].name
            manifest.write_text(json.dumps(dict(status="complete", evidence="real",
                                                attempts=attempts)))
            paths[0].write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                verified_stack_inputs(folder)
            manifest.write_text(json.dumps(dict(status="complete",
                                                evidence="simulation_only_not_real_raw",
                                                attempts=attempts)))
            with self.assertRaisesRegex(ValueError, "Simulation"):
                verified_stack_inputs(folder)

    def test_pipeline_handoff_uses_verified_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            imported = Path(temporary) / "imported"
            imported.mkdir()
            manifest = {"frames": [{"file": "frame0.tiff", "white_level": 16383},
                                   {"file": "frame1.tiff", "white_level": 16383}]}
            (imported / "input.json").write_text(json.dumps(manifest))
            with patch("camera_dev.omega_usb_offline.import_verified_stack") as importing, \
                 patch("computational.omega_pipeline.load_verified_mosaics",
                       return_value=([1, 2], manifest)) as loading, \
                 patch("computational.omega_pipeline.run_mosaic_pipeline",
                       return_value={"accepted": 2}) as stacking:
                result = process_verified_stack(Path(temporary) / "capture", imported,
                                                Path(temporary) / "stack")
            self.assertEqual({"accepted": 2}, result)
            importing.assert_called_once()
            self.assertEqual(2, len(loading.call_args.args[0]))
            self.assertEqual(16383, stacking.call_args.kwargs["white"])
