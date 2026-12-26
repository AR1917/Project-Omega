# Architecture

The camera application is in `OM-Kamera-A7II`. `RawFile` decodes Sony ARW and `RawTools` exports DNG and performs guarded RAW Mean fusion. `AlphaRawStackQuality` selects and aligns frames. `AlphaExposureMatch`, `AlphaImpulseGuard`, and `AlphaMergeReport` support exposure matching, transient outlier screening, and diagnostics. `computational` contains desktop processing and tests. `camera_dev` contains validation, benchmark, and development scripts. The standalone camera application must remain usable without the desktop tools.
