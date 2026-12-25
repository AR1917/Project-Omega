# ALPHA UNLOCKED v1.0 RC1 — photography source candidate
Not a validated release, APK or firmware. Target ILCE-7M2 4.01 only. Latest changes: four original creative-style recipes, conservative HDR and scene-change advisories, shutter-floor planning helper (not connected to Auto ISO), adaptive preview worker pacing. Existing app and desktop engine retained. No new native writes. Color recipes use existing native style setters; actual support and appearance unverified. Preview frame change is not subject motion. HDR advice does not trigger capture.

| Priority | Status |
|---|---|
| P1 native AF / eye recognition | pending hardware API validation; existing native face mode setting only |
| P1 motion-aware ISO | advisory and tested helper only |
| P2 HDR / focus bracket | existing sequencer retained; new HDR advisory, no new automatic capture integration |
| P2 on-camera stacking | unverified upstream; desktop prototype retained |
| P3 color | four recipes added to existing LookSetting; no new RAW color science |
| P3 shooting modes / WB | pending; recipes use fixed WB shifts |
| P4 performance | adaptive worker interval implemented, no measured camera speed or battery gain |
| P4 startup / shutter response | pending |

## Validation gates before final v1.0
1. Build Android APK using README prerequisites; inspect manifest, package and dependencies. No firmware flashing.
2. Confirm model and version, backup SD, charged battery, stock baseline. Review inherited network/debug functionality before installing; keep networking disabled during initial testing.
3. Verify install/uninstall, startup, normal capture, RAW file integrity, controls and recovery. Stop on unexpected behavior.
4. Test each preview feature separately, compare focus hit rate and exposure against stock under matched conditions; measure preview latency, battery and temperature. Verify color recipes individually and restore settings.
5. Verify native focus API read-only first. Do not write unknown coordinates or patch firmware. Only after supported control semantics are established consider bounded writes.
6. Test actual ARW stacks on Mac; compare alignment, ghosts and output detail. No claim of native 96 MP.
7. Final release requires successful hardware tests and documented rollback. No physical tests or Android compilation performed here.

Offline tests: 63 Java checks and 7 Python tests passed; see logs. These are not hardware tests.
