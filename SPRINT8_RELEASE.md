# ALPHA UNLOCKED — Camera Sprint 8 (manual checkpoint)

Source-only camera branch derived from the user-provided `ALPHA_UNLOCKED_CAMERA_SPRINT7(1).zip`. Target: Sony ILCE-7M2 firmware 4.01, standalone camera application; no desktop editor development or firmware flashing. This release does not replace another automation's checkpoint.

## Five implemented improvements

1. **RAW parser and read-boundary defense:** validates TIFF magic and pointers, single contiguous strip geometry, payload length, supported sample layout, metadata allocation budget, numeric entry bounds, and row/band destination capacity before Java/JNI decoding. Conservative layout requirements may reject valid but unsupported files. Real ILCE-7M2 compressed/uncompressed ARW samples still need regression testing.
2. **RAW-stack compatibility:** rejects repeated canonical input paths and mismatched camera identity, raw and visible geometry, CFA pattern, sample depth/compression, or black/white calibration. Accepts only 2–4096 source frames (FOCUS retains the existing ten-frame limit). This prevents known mismatches, not motion, exposure changes, lens changes or alignment errors; the inherited stacking algorithms still assume registration and compatible exposure.
3. **CFA-phase-correct additive stacking:** SUM now subtracts accumulated black offset independently for all four Bayer phases, instead of using only the first column phase of each row. Uses a long subtraction and clips to the white level. Native accumulation is unchanged; the SUM finishing step is Java. Synthetic equal and unequal phase-level samples confirm the expected values. No claim of measured noise or dynamic-range gains.
4. **Non-destructive RAW exports:** DNG, standard/quality/detail/clean TIFF and PNG reserve a new path rather than deleting existing files; failed and canceled writes attempt to remove only the output created by this call. Existing output path collisions now report failure rather than overwrite. Source/derived image byte preservation and canceled exports are host-tested. Camera SD-card semantics and abrupt power-loss behavior are untested. Legacy HEIF/AVIF writer is unchanged and not covered by this guarantee.
5. **Portrait-motion continuity:** rejects implausible jumps from reused face IDs (center displacement exceeds 75% of mean face size along either axis); re-ranks subjects without stale ID preference. Suppresses unreliable motion/prediction hints, not native Eye AF changes. The threshold is a conservative heuristic, not calibrated with actual portraits.

## Verification
- All pre-existing Java test classes rerun successfully; 52 new checks in AlphaSprint8Test, including synthetic ARW files, stack arithmetic and recognized TIFF/PNG outputs.
- JVM compiler module uses Java 8 source/target flags but cannot enforce Java 8 API surface without the full JDK. Camera-side Java classes changed here are included in the host compile.
- Python test suite could not be rerun in this environment: pytest is not installed. Sprint 7's archived 171-pass result is historical, not a Sprint 8 result. The entire computational directory was kept byte-identical.
- No Android SDK/NDK, device connection, APK build, native library build, or camera hardware test was available. Experimental RAW backend stays disabled. No modified firmware or installable APK is claimed.
- Embedded Mac DEV31 ZIP SHA-256 unchanged. Parent archive unmodified. Source-level compatibility, sensor quality and runtime behavior require real-device validation.

## Next
Obtain the Android SDK/NDK and a verified camera-specific build environment; compile the entire app against Sony declarations; test compressed/uncompressed ARW from the actual camera, existing file collisions on SD, phase-specific SUM output, and face-ID continuity on real scenes. Do not install on the camera until compatibility and device recovery preparations are verified.
