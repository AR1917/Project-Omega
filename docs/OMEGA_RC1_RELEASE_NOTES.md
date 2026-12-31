# OMEGA_A7II_RC1 Release Notes

- **Target Camera**: Sony Alpha a7 II (`ILCE-7M2`), Firmware `4.01`
- **Branch**: `dev/camera-release-candidate`
- **Base Commit**: `58b96f2a009ffe5ec43a4f901d67da2427522bb1`
- **Status**: `BLOCKED` on APK packaging in cloud VM due to Maven Central HTTP 429 rate-limiting (`repo.maven.apache.org` when running `bash gradlew assembleDebug lint`); all host Java (71 suites) and Python (384 tests) gates pass.

## Key Changes
- Added [`AlphaRcSessionManager`](file:///home/antigravity/AR1917/Project-Omega/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRcSessionManager.java) implementing:
  - Preview-only startup with zero spontaneous shutter or focus lock
  - `MENU`/`BACK` escape from every UI state with held-key deduplication
  - Bounded RAW burst policy (`2..5` frames max for RC1) with battery, card-space, and busy/thermal fail-closed guards
  - Durable capture journal (`PLANNED -> AUTHORIZED -> SHUTTER_REQUESTED -> VALIDATED / UNCERTAIN / CANCELLED`) with no automatic retry
  - Hard `16 MiB` workspace admission budget (`tryAllocateWorkspace` / `releaseWorkspace`)
  - Idempotent `closeSafely()` lifecycle cleanup
- Preserved `libomkroot.so` exclusion in `OM-Kamera-A7II/app/build.gradle`.
