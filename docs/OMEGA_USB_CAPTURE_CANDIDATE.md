# Project Omega — USB capture reliability candidate (2026-12-31)

Target: Sony ILCE-7M2 on macOS, firmware 4.01 as reported by operator.
Base repository commit: 4ec9492505d772ec724e89fbcf06b577814a7662.

## Evidence and scope

Operator logs established USB device detection, a live preview, successful 6000×4000 ARW downloads, five RAW+JPEG pairs at 30-second spacing, and ten pairs at ten-second spacing. Faster tests showed intermittent I/O failure, including a 5-second run stopping on frame 17 and a 3-second RAW-only run failing on frame 1. The camera's connection display and libusb re-enumeration were observed; causation remains unresolved.

This candidate adds a host capture orchestration module only. It is not a camera firmware or cable-board modification, not an image quality upgrade, and not yet a physically validated fix. It does not alter the existing computational image or Java camera pipeline.

## Run offline; no camera required

From repository root:

```sh
python3 -m unittest camera_dev.test_omega_usb_capture -v
python3 -m camera_dev.omega_usb_capture --output "$HOME/Desktop/Omega-Simulation" --frames 1
```

Simulation produces deliberately non-image .sim payloads, never fake ARW files. The CLI does not access a camera unless explicitly activated in live mode. The tests use a deterministic clock, simulator, and mocked native binding, not actual photos.

## Capture design

- One native Python gphoto2 camera session per run; setup is bounded to three initialization/readiness attempts before any shutter. Setup cleanup failure prevents further retries.
- Explicit live activation and operator confirmation of PC Remote, manual lens focus, and RAW-only quality; native detection additionally requires one matching Sony Control device. No camera configuration writes.
- Five-attempt ceiling; a 10-second minimum nominal start interval chosen from user logs. Slow transfers always receive a minimum two-second cooldown; no catch-up shutter burst.
- Persistent on-disk journal records each pending shutter before capture and each known object before transfer. On ambiguous shutter, stop without a replacement exposure. Reconcile manually before beginning a new run.
- One retry of a failed download is permitted for the same returned remote path within the same session. It never repeats a shutter. Failed partial files are retained.
- Bytes are staged in a new unique private session folder and compared against a SHA-256 and byte length computed from the library's received buffer. A full-frame RAW decode check requires 6000×4000 visible pixels; local files are published without overwriting any existing file.
- No camera deletion API, firmware write, privilege escalation or process termination. This does not guarantee that the Sony PC Remote transient buffer persists on its SD card or across sessions; only independently checked local copies are relied upon.
- Driver teardown warnings are kept distinct from verified local transfers. Native library calls can still block until the native driver returns; there is no proven hard watchdog or automatic USB reconnection after an uncertain shutter.

## Verification

21 focused unit tests passed in Python 3.12.16 in the development environment, plus a one-frame CLI simulation. Zero physical shutter attempts were made for this candidate. Native gphoto2 and rawpy runtime behavior on the user's Mac remains untested. The capture adapter follows the Python gphoto2 API documented at https://github.com/jim-easterbrook/python-gphoto2/blob/main/examples/capture-image.py and https://github.com/jim-easterbrook/python-gphoto2 ; dependencies are optional for simulation. The native binding and bundled/native libgphoto2 versions and license terms must be reviewed on the Mac before live testing. The existing project uses rawpy; no base dependency changes are made here.

The package author could not run the full checkout gates. The integration branch has now passed 363 Python tests and 10 subtests, all Java host tests, the strict image-quality regression gate, requirement traceability validation, and manifest validation. No thresholds, tests, or capture files were removed.

## Next verification (no physical photos until separately approved)

1. Apply the candidate patch to the verified base or review it against newer changes, then run the full project gates as required by AGENTS.md:
   `python -m pytest -q`, `sh test.sh`, `python camera_dev/regression_gate.py`, and `python camera_dev/check_requirements_trace.py`.
2. Check Mac optional dependency versions and detection/readiness without releasing the shutter. Do not work around macOS protections or attempt to flash.
3. Only after those checks and operator approval, conduct one controlled live run of at most five RAW-only frames with a ten-second nominal interval. Inspect the manifest and compare each file against an independent decode. No goal of faster cadence until transfer and cleanup are characterized.
4. Future work: non-shutter preview telemetry, explicit recovery UX, USB contention diagnostics, and a bounded native worker/watchdog that preserves unresolved shutter states.

## Integration checkpoint

Integrated on the current GitHub main baseline in development branch `dev/usb-capture-candidate`. The offline engine now blocks a new run when a previous capture journal contains an unresolved shutter or transfer. This strengthens the original recovery contract. Full regression gate results are recorded here. The gate passed 12 inverse cases and 6 suite scenes with a 160.3 MB peak RSS. No physical camera capture was performed.
