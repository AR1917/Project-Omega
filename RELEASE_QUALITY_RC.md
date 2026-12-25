# ALPHA UNLOCKED — Quality release candidate (source only)
Target: ILCE-7M2 firmware 4.01. Not a final product or installable APK.

New: calibrated affine eye-coordinate mapping and conservative blink/focus readiness helpers, independently tested, not wired to camera controls. Mapping refuses uncalibrated or out-of-range coordinates. No native AF algorithm modification, automatic eye targeting, continuous tracking or motion prediction. The 150 ms freshness limit is an unvalidated engineering default.

Optional desktop combined HDR/focus fusion: `python computational/quality.py manifest.json -o result.tiff` with manifest `[ {"files":["frame1.tiff","frame2.tiff"],"ev":[0,1]} ]`. Each group represents a single focus distance, exposure offsets relative to a common baseline. All frames must be prealigned, same dimensions, linear RGB. ARW decoding requires rawpy and remains untested with actual camera files. Output is floating-point TIFF, not RAW; no automatic focus breathing compensation or lens calibration. Optional `--sharpen 0.2`. Does not overwrite existing output. No laptop needed for existing camera capture sequences, but this merge runs on desktop.

Remaining blockers: complete Android build, physical camera validation, native RAW acquisition and storage, eye coordinate calibration and verified blink semantics, automatic eye AF and subject tracking, automatic exposure integration, lens-specific calibration, native computational merging, unified mode UI, real-image quality benchmarks. Native processing remains disabled. Factory firmware and thermal safeguards unchanged.

Build preparation on Mac: JDK 17, Android SDK platform 35 and build tools 35.0.0, then `cd OM-Kamera-A7II && ./gradlew assembleDebug`. This command is not an installation instruction. Review build and compatibility before installation. Offline tests: `./test.sh` and `cd computational && python -m unittest discover -v`.
