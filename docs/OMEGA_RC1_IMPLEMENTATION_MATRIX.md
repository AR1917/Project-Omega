# OMEGA_A7II_RC1 Implementation Matrix

| Feature / Component | Status | Evidence / Location | Notes |
|---|---|---|---|
| `AlphaRcSessionManager` | Production-integrated (Batch 2) & Host-tested | `AlphaRcSessionManager.java`, `AlphaRcSessionManagerTest.java` | Wired into `MainActivity` lifecycle/key/shutter gates |
| `MainActivity` + `CameraSession` | Production-implemented (unverified on hardware) | `MainActivity.java`, `CameraSession.java` | `com.sony.scalar.*` requires physical ILCE-7M2 |
| `AlphaWheelGuard`, `AlphaApiGuard`, `AlphaRingLog` | Production-integrated & Host-tested | `MainActivity.java` | Active in `MainActivity` |
| `AlphaSafeWrite`, `AlphaStagedExport`, `AlphaSettingsTransaction` | Host-tested | `tests/AlphaSafeWriteExportTest.java`, `AlphaSettingsTransactionTest.java` | Atomic file write & rollback contracts |
| `AlphaSonyRawBackend` | Intentionally disabled (`verified=false`) | `AlphaSonyRawBackend.java` | Refuses unverified direct RAW ownership |
| `librawcore.so`, `libomkheif.so` | Prebuilt `armeabi` binaries | `app/src/main/jniLibs/armeabi/` | `libomkroot.so` excluded in `build.gradle` |
| Python `computational/*` (Sprints 3–7) | Host-tested / Synthetic-only | `computational/benchmark_*.py` | Desktop/host reference only; not camera-executable |
| Local Mac Preview V2 uncommitted patch | **Blocked** pending source reconciliation | Local `~/Developer/Project-Omega` | Not present in cloud GitHub repo |
| Physical ILCE-7M2 APK install & capture | **Blocked** pending owner authorization | `docs/OMEGA_RC1_PHYSICAL_ACCEPTANCE_RUNBOOK.md` | No physical camera access |
