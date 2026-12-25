# Sprint 10 · Sony API capability evidence

Android version `1.0-sprint10` with version code `111`. Target Sony ILCE-7M2 firmware 4.01.

Open the Sony API submenu under Info to see the signatures exposed to the running app and observations from the current camera session. JPEG responses, valid focus-area responses and face or eye callbacks are recorded on their existing paths. Registering a listener earns its own status. Observations expire when the camera session closes, and callbacks from another session are discarded.

The menu inventories the available frame metadata and RAW filter declarations. Camera tests still need to establish the preview timebase, image geometry and supported RAW behavior. The 4.01 camera profile and original ARW comparison were deferred for this release.

The Java and Python suites passed. Two clean offline unsigned APKs matched byte for byte. The debug APK passed Android v1 signature verification. APK hashes and evidence digests are in [SPRINT10_CHECKPOINT.json](SPRINT10_CHECKPOINT.json).
