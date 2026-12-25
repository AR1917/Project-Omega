# DEV27 — Camera integration and reliability
Parent DEV26; baseline 163 passed. Final 167 Python tests passed; Java regression exit 0, nine new gate checks. Five work items:
1. Preview integration audit and host-tested AlphaPreviewGate: verified timing/geometry/tracking, generation, freshness and capture state required. No live integration because existing JPEG path lacks native ROI and sensor timestamps. Replace Double.isFinite in geometry class with older Java-compatible finite checks; Android build not tested.
2. Geometry validation: reject displacement outside preview, excessive uncertainty, nonfinite results and Python dimensions beyond Java int. Nine invalid/overflow JVM/Python scenarios tested. Initial failure: extreme finite interval produced finite output, so corrected overflow fixture and added physical displacement bounds. Initial log retained.
3. Exact capture-session replay rereads EXIF and hashes; rejects modified records or bytes. Mock metadata backend only.
4. Calibration coverage replays each optical record, requires explicit EXIF lens mapping, rejects repeated cells and patch hashes. 100 GM II and 30 prime region/setting cells planned; synthetic test only, no actual measurements claimed.
5. Physical runbook and hardware log replay; detects changed logs and lists nonpassing stages, never certifies hardware. No installation commands until verified route.
Defaults and firmware unchanged; no genuine sharpness gain established. Real ARW, macOS, full Android build, camera and native preview provenance remain blockers.
