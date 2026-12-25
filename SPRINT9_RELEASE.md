# ALPHA UNLOCKED — Camera Sprint 9 manual checkpoint (build gate blocked)

Parent: the verified user-authorized Sprint 8 manual cumulative archive. Target: ILCE-7M2 firmware 4.01 only. No firmware, native binaries, Mac editor, installation or device settings were modified.

## Five implemented and host-tested changes
1. Read-only, fail-closed development preflight: verifies full JDK, locally cached pinned Gradle and AGP, Android platform/build-tools presence, and preserved Mac checksum. Does not execute Gradle, load device libraries, or download dependencies. Presence is only a prerequisite; an actual offline build can still fail.
2. Native artifact audit: parses ELF headers, requires 32-bit little-endian ARM EABI5 shared objects, records SHA-256 and DT_NEEDED when readelf is present. The inherited root component is flagged (never invoked); library existence and machine architecture do not certify deployment.
3. Static Sony declaration inventory: reads Java classfiles without loading camera classes, verifies 14 selected field/method descriptors including inherited methods within the archive, records source JAR identity. All 14 resolve in the bundled stubs. These are not runtime capability probes.
4. Read-only genuine-RAW validation harness: accepts operator-supplied ARW paths; validates Sony ILCE-7M2 metadata and exercises the camera's Java decoder over every row. Records source SHA-256 before/after, decoded 16-bit stream SHA-256, four-phase count/min/max/sum, black/white threshold counts and explicitly unverified provenance. No image or source is written by this tool. Synthetic fixtures validate behavior; no genuine RAW was available.
5. In-camera RAW decoder hardening: rejects non-Bayer CFA declarations and invalid black/white calibration instead of silently masking arbitrary CFA values. Existing absent-CFA defaults remain unchanged. This is a conservative compatibility check, not physical sensor calibration. Genuine compressed/uncompressed ARW regression is outstanding.

## Verification
- Entire prior Java host suite + 23 new checks passed with compiler module fallback; no Java 8 API surface or Android runtime certification.
- Six Python unittest diagnostic tests passed. Existing computational pytest suite unavailable (pytest missing) and byte-identical to parent.
- Three inherited ARM shared objects inspected, no native build or execution. No APK.
- Sony API descriptors resolved 14/14 from the provided stub JAR. Nothing verifies their implementation on an ILCE-7M2.
- No genuine operator-supplied ARW samples were present. No device was connected.
- Native RAW experimental backend remains disabled. Mac branch identical.

## Required gate before dependent sprints
A complete Android build did not occur. Missing: full JDK, cached Gradle 8.14.3 distribution, cached AGP 8.13.2, Android SDK platform 35 and build-tools. Obtain those through a supported build environment; allow dependencies to be fetched only there if needed. The inherited armeabi prebuilts are not newly built. Independent native rebuilding requires the matching legacy ARM NDK and encoder dependencies; no unverified replacements.

On a compatible local build host, run:
  python3 camera_dev/preflight.py
It exits 2 if prerequisite files are missing. A zero exit is only permission to attempt a build, not approval to install. In OM-Kamera-A7II, run a reviewed local Gradle offline assemble task and retain the complete output, artifact hash and dependency inventory. Do not install on camera. Inspect the inherited root/network functionality, confirm it is disabled or excluded from the candidate, inspect the APK and verify the normal model-specific app-only removal route before hardware tests.

Acquire original untouched compressed and uncompressed ARW files from Sony ILCE-7M2 firmware 4.01, ideally same fixed scene at ISO 100 and 3200, with known exposure settings. Copy only, do not edit. Run:
  bash camera_dev/raw_validate.sh /absolute/path/first.ARW /absolute/path/second.ARW
Compare geometry, CFA and known pixels to an independent trusted decoder. Use recorded camera settings and operator provenance; EXIF alone is not proof. Native decoder parity must be verified separately. Do not infer a quality gain from statistics or synthetic tests.

Sprints 10 through 21 are pending because the user requested genuine build/API feasibility first. No later sprint or 65-improvement target is being claimed complete. No remote camera action.
