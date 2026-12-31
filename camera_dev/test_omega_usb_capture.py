import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from camera_dev.omega_usb_capture import (
    RemoteFile, Simulator, SonyGPhoto, hash_file, run, validate_simulated, write_payload,
)


class Clock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def sleep(self, duration):
        self.sleeps.append(duration)
        self.now += duration

    def monotonic(self):
        return self.now


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.output = Path(self.temp.name)
        self.clock = Clock()

    def tearDown(self):
        self.temp.cleanup()

    def execute(self, camera, **kwargs):
        directory = run(camera, self.output, validator=kwargs.pop("validator", validate_simulated),
                        monotonic=self.clock.monotonic, sleep=self.clock.sleep, **kwargs)
        return directory, json.loads((directory / "manifest.json").read_text())

    def simulator(self, **kwargs):
        return Simulator(self.clock.sleep, **kwargs)

    def test_one_session_five_frames_byte_exact(self):
        camera = self.simulator()
        directory, state = self.execute(camera)
        self.assertEqual("complete", state["status"])
        self.assertEqual("simulation_only_not_real_raw", state["evidence"])
        self.assertEqual((1, 5, 1), (camera.opens, camera.shutters, camera.closes))
        self.assertEqual(5, len(list(directory.glob("frame-*.sim"))))
        self.assertFalse(list(directory.glob("*.part*")))
        for entry in state["attempts"]:
            content = b"OMEGA SIMULATION ONLY\n" + entry["remote"]["name"].encode()
            self.assertEqual("complete", entry["state"])
            self.assertEqual(content, (directory / entry["local_path"]).read_bytes())
            self.assertEqual(hashlib.sha256(content).hexdigest(), entry["sha256"])
            self.assertEqual(len(content), entry["bytes"])

    def test_before_shutter_journal_is_durable(self):
        camera = self.simulator()
        original = camera.capture

        def check():
            directory = next(self.output.iterdir())
            state = json.loads((directory / "manifest.json").read_text())
            self.assertEqual("shutter_pending", state["attempts"][-1]["state"])
            return original()

        camera.capture = check
        _, state = self.execute(camera, frames=1)
        self.assertEqual("complete", state["status"])

    def test_ambiguous_shutter_stops_no_retry(self):
        camera = self.simulator(fail_at=2)
        directory, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(2, camera.shutters)
        self.assertEqual(1, camera.closes)
        self.assertEqual("complete", state["attempts"][0]["state"])
        self.assertEqual("unresolved", state["attempts"][1]["state"])
        self.assertEqual("shutter_pending", state["attempts"][1]["failed_from"])
        self.assertEqual(1, len(list(directory.glob("frame-*.sim"))))
        next_camera = self.simulator()
        next_camera.evidence = "hardware_unvalidated_native_backend"
        with self.assertRaisesRegex(RuntimeError, "Reconcile unresolved capture"):
            self.execute(next_camera, frames=1)

    def test_setup_retry_before_any_shutter(self):
        camera = self.simulator()
        original = camera.ready
        attempted = []

        def ready():
            attempted.append(camera.shutters)
            if len(attempted) < 3:
                raise OSError("simulated busy")
            original()

        camera.ready = ready
        _, state = self.execute(camera, frames=1)
        self.assertEqual("complete", state["status"])
        self.assertEqual([0, 0, 0], attempted)
        self.assertEqual((3, 1, 3), (camera.opens, camera.shutters, camera.closes))
        self.assertEqual(2, len(state["setup_errors"]))

    def test_setup_exhaustion_never_shoots(self):
        camera = self.simulator()

        def ready():
            raise OSError("busy")

        camera.ready = ready
        _, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(0, camera.shutters)
        self.assertEqual(3, camera.closes)
        self.assertEqual([], state["attempts"])

    def test_setup_cleanup_failure_no_reconnect(self):
        camera = self.simulator()

        def fail():
            raise OSError("failure")

        camera.ready = fail
        camera.close = fail
        _, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(1, camera.opens)
        self.assertEqual(0, camera.shutters)

    def test_retry_known_transfer_only_and_keep_partial(self):
        camera = self.simulator()
        original = camera.download
        remotes = []

        def transfer(remote, target):
            remotes.append(remote)
            if len(remotes) == 1:
                target.write_bytes(b"partial")
                raise OSError("link lost")
            return original(remote, target)

        camera.download = transfer
        directory, state = self.execute(camera, frames=1)
        self.assertEqual("complete", state["status"])
        self.assertEqual(1, camera.shutters)
        self.assertEqual(remotes[0], remotes[1])
        self.assertEqual(b"partial", (directory / "frame-01.attempt-1.part.sim").read_bytes())
        self.assertEqual("download_failed", state["attempts"][0]["transfer_attempts"][0]["state"])

    def test_download_exhaustion_stops_without_new_shutter(self):
        camera = self.simulator()

        def transfer(remote, target):
            target.write_bytes(b"partial")
            raise OSError("lost link")

        camera.download = transfer
        directory, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(1, camera.shutters)
        self.assertEqual(2, len(list(directory.glob("*.part.sim"))))
        self.assertEqual("remote_known", state["attempts"][0]["failed_from"])

    def test_checksum_mismatch_not_published(self):
        camera = self.simulator()

        def transfer(remote, target):
            result = write_payload(target, b"payload")
            with target.open("ab") as stream:
                stream.write(b"corrupt")
            return result

        camera.download = transfer
        directory, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertFalse((directory / "frame-01.sim").exists())
        self.assertTrue((directory / "frame-01.attempt-1.part.sim").exists())
        self.assertEqual(1, len(state["attempts"][0]["transfer_attempts"]))

    def test_empty_file_not_published(self):
        camera = self.simulator()
        camera.download = lambda remote, target: write_payload(target, b"")
        directory, state = self.execute(camera)
        self.assertEqual("stopped", state["status"])
        self.assertFalse((directory / "frame-01.sim").exists())

    def test_decode_failure_stops(self):
        def invalid(path):
            raise ValueError("decode error")

        camera = self.simulator()
        directory, state = self.execute(camera, validator=invalid)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(1, camera.shutters)
        self.assertFalse((directory / "frame-01.sim").exists())

    def test_unexpected_jpeg_and_untrusted_name(self):
        for name in ("file.JPG", "../file.ARW", "bad\\file.ARW", ""):
            with self.subTest(name=name):
                camera = self.simulator()
                camera.capture = lambda: RemoteFile("/", name)
                camera.download = lambda *args: self.fail("must not download unexpected path")
                _, state = self.execute(camera)
                self.assertEqual("stopped", state["status"])
                self.assertEqual("unresolved", state["attempts"][0]["state"])

    def test_no_overwrites_across_runs(self):
        first, _ = self.execute(self.simulator(), frames=1)
        first_hash = hash_file(first / "frame-01.sim")
        second, _ = self.execute(self.simulator(), frames=1)
        self.assertNotEqual(first, second)
        self.assertEqual(first_hash, hash_file(first / "frame-01.sim"))

    def test_no_overwrite_if_final_path_is_occupied(self):
        camera = self.simulator()
        def create_competing_file(path):
            (path.parent / "frame-01.sim").write_bytes(b"existing")
            return validate_simulated(path)

        directory, state = self.execute(camera, validator=create_competing_file)
        self.assertEqual("stopped", state["status"])
        self.assertEqual(b"existing", (directory / "frame-01.sim").read_bytes())
        self.assertEqual("verified_pending_publish", state["attempts"][0]["failed_from"])

    def test_slow_transfer_does_not_catch_up(self):
        camera = self.simulator()
        original = camera.download
        starts = []
        original_capture = camera.capture

        def capture():
            starts.append(self.clock.now)
            return original_capture()

        def slow(remote, target):
            self.clock.sleep(13)
            return original(remote, target)

        camera.capture = capture
        camera.download = slow
        self.execute(camera, frames=3)
        for earlier, later in zip(starts, starts[1:]):
            self.assertAlmostEqual(17.2, later - earlier)

    def test_normal_interval(self):
        camera = self.simulator()
        starts = []
        original = camera.capture
        def capture():
            starts.append(self.clock.now)
            return original()
        camera.capture = capture
        self.execute(camera, frames=3)
        self.assertEqual([0, 10, 20], starts)

    def test_cleanup_warning_does_not_erase_success(self):
        camera = self.simulator()
        def fail():
            raise OSError("driver reattach failed")
        camera.close = fail
        directory, state = self.execute(camera, frames=1)
        self.assertEqual("complete_with_cleanup_warning", state["status"])
        self.assertIn("reattach", state["cleanup_error"])
        self.assertTrue((directory / "frame-01.sim").exists())

    def test_invalid_arguments_before_open(self):
        for frames, interval in ((0, 10), (6, 10), (True, 10), (5, 3),
                                 (5, float("nan")), (5, float("inf"))):
            with self.subTest(frames=frames, interval=interval):
                camera = self.simulator()
                with self.assertRaises(ValueError):
                    self.execute(camera, frames=frames, interval=interval)
                self.assertEqual(0, camera.opens)

    def test_native_adapter_calls_only_expected_operations(self):
        calls = []
        payload = b"API contract fixture; not a real ARW"

        class CameraAPI:
            @staticmethod
            def autodetect():
                calls.append("detect")
                return [("Sony ILCE-7M2 (Control)", "usb:000,001")]

            def init(self):
                calls.append("init")

            def get_config(self):
                calls.append("read_config")
                return SimpleNamespace(get_child_by_name=lambda name: SimpleNamespace(
                    get_value=lambda: "RAW"))

            def capture(self, kind):
                calls.append(("capture", kind))
                return SimpleNamespace(folder="/", name="DSC001.ARW")

            def file_get(self, folder, name, kind):
                calls.append(("file_get", folder, name, kind))
                return SimpleNamespace(get_data_and_size=lambda: memoryview(payload))

            def exit(self):
                calls.append("exit")

        gp = SimpleNamespace(Camera=CameraAPI, GP_CAPTURE_IMAGE=1, GP_FILE_TYPE_NORMAL=2)
        with patch.dict("sys.modules", {"gphoto2": gp}):
            camera = SonyGPhoto()
            camera.open()
            camera.ready()
            remote = camera.capture()
            target = self.output / "test.part"
            received = camera.download(remote, target)
            camera.close()
        self.assertEqual(["detect", "init", "read_config", ("capture", 1),
                          ("file_get", "/", "DSC001.ARW", 2), "exit"], calls)
        self.assertEqual(payload, target.read_bytes())
        self.assertEqual(hash_file(target), received)

    def test_native_adapter_rejects_ambiguous_device(self):
        class CameraAPI:
            @staticmethod
            def autodetect():
                return [("Sony ILCE-7M2 (Control)", "usb:1"), ("Other", "usb:2")]

            def __init__(self):
                raise AssertionError("must not initialize ambiguous cameras")

        with patch.dict("sys.modules", {"gphoto2": SimpleNamespace(Camera=CameraAPI)}):
            with self.assertRaises(RuntimeError):
                SonyGPhoto().open()

    def test_keyboard_interrupt_preserves_unresolved_shutter(self):
        camera = self.simulator()
        def interrupt():
            raise KeyboardInterrupt()
        camera.capture = interrupt
        with self.assertRaises(KeyboardInterrupt):
            self.execute(camera)
        directory = next(self.output.iterdir())
        state = json.loads((directory / "manifest.json").read_text())
        self.assertEqual("stopped", state["status"])
        self.assertEqual("unresolved", state["attempts"][0]["state"])
        self.assertEqual(1, camera.closes)


if __name__ == "__main__":
    unittest.main()
