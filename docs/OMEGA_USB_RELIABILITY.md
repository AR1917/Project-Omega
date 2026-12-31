# USB capture reliability sprint

Starting branch commit: `b56d22eadab6f5111cae10c78f3a09a645b09bc4`. This is an offline verification of the native adapter contract and simulator. Zero physical shutter attempts were made.

## Behavior

- Sony device detection, initialization, `get_config`, `get_child_by_name`, capture, `file_get`, and exit use the documented python-gphoto2 methods. Capability discovery reads widget values only. It reports their presence without claiming that remote writes or Live View work on the ILCE-7M2. No camera configuration write API is called.
- Connection loss before shutter, unreadable configuration or busy camera, uncertain shutter result, and known-object transfer failure have separate exception types and journal states. The camera is checked again before each live shutter. No shutter call is retried.
- A per-user nonblocking process lock serializes native runs across output folders. A second process fails before opening the camera. The lock is released by the OS after process exit. It does not coordinate with unrelated gphoto2 applications.
- The session deadline is checked before each shutter. It cannot interrupt a blocked libgphoto2 native call. Setup has at most three attempts and a known file has at most two transfer attempts. A call that returns after the deadline can finish local preservation, then the next shutter is withheld.
- The manifest inspector verifies schema, requested count, frame order, state and SHA-256 plus byte length of every published file. An explicit offline recovery function can finish a previously verified local hard link after a crash. Pending or uncertain shutters are never replayed. Corrupt or conflicting staging files stop recovery.
- Offline burst planning treats duplicate, out-of-order and expired preview samples as insufficient evidence and selects one frame. Simulated exposure and preview controls remain separate from native capabilities.

## Evidence and limits

The focused suite covers concurrent access, native error classification, read-only discovery, session deadline, published-file corruption, local publication recovery, stale preview age, simulated disconnection, partial transfer and ambiguous shutter behavior. The final local gate passed 375 Python tests and 10 subtests, all 70 Java host test files, 12 inverse cases, 6 image-quality suite scenes, requirement traceability, and JSON manifest validation. The image-quality gate took 31.71 seconds with 159.0 MB peak RSS. The pre-change baseline passed 370 Python tests and 10 subtests. Existing RAW photographs were not modified.

The native binding and Sony PC Remote behavior have not been tested with the camera. Native `init`, `get_config`, `capture`, `file_get`, and `exit` may block inside libgphoto2 and have no safe Python hard timeout. A separate supervised hardware qualification is required to establish actual widget names, transfer readiness, USB recovery, and Live View support.

API reference: https://github.com/jim-easterbrook/python-gphoto2/blob/main/examples/capture-image.py and https://github.com/jim-easterbrook/python-gphoto2

No focused test failed in this sprint. An earlier full-gate run was stopped after the traceability scope expanded. The final run completed and passed.
