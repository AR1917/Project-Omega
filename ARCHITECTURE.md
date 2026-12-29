# Architecture

The camera application is in `OM-Kamera-A7II`. `RawFile` decodes Sony ARW and `RawTools` exports DNG and performs guarded RAW Mean fusion. `AlphaRawStackQuality` selects and aligns frames. `AlphaExposureMatch`, `AlphaImpulseGuard`, and `AlphaMergeReport` support exposure matching, transient outlier screening, and diagnostics. `AlphaWheelGuard`, `AlphaApiGuard`, `AlphaMediaIndex`, `AlphaSettingsTransaction`, `AlphaSafeWrite`, `AlphaTelemetry`, `AlphaBurstReadiness`, `AlphaLevelFilter`, `AlphaHyperfocal`, `AlphaFocusStepCalibration`, `AlphaRecipeStore`, and `AlphaRingLog` provide host-testable camera/API safety contracts.

`computational/` contains desktop processing, registration, reconstruction, panorama stitching, Wi-Fi pull CLI, and tests. `camera_dev/` contains validation, benchmark, manifest checking, non-regression gating, and checkpoint sync scripts. The standalone camera application remains usable without the desktop tools.

```mermaid
sequenceDiagram
    participant Cam as OM-Kamera-A7II
    participant Pull as camera_pull.py
    participant Reg as Registration / Geometry
    participant Rec as CFA Inverse / Multiscale
    participant Out as omega_pipeline.py
    Pull->>Cam: GET /api/media?limit=N
    Cam-->>Pull: Paired ARW + JPG JSON (schema v1)
    Pull->>Cam: GET /api/file?path=... (Range: bytes=...)
    Pull->>Cam: GET /api/sha256?path=...
    Pull->>Reg: Matched verified uint16 mosaics
    Reg->>Rec: Shifts + confidence + defect masks
    Rec->>Out: Reconstructed linear DN + variance
    Out-->>Out: 16-bit TIFF + provenance.json + REPORT.md
```
