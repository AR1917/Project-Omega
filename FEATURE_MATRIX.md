# Feature matrix

| Capability | Current implementation | Evidence | Remaining work |
|---|---|---|---|
| Sony ARW decoding | Java compressed and uncompressed paths; `computational/verified_arw.py` | Sprint 9/24 parity (`camera_dev/evidence/omega-decoder-parity.json`) | Camera throughput |
| DNG export | Standalone camera app (`AlphaStagedExport.java`, `AlphaSafeWrite.java`) | Sprint 23 host build + `tests/AlphaSafeWriteExportTest.java` | Physical install and export trial |
| RAW Mean | Guarded fusion, exposure matching and diagnostics (`computational/omega_pipeline.py`) | 21 full-resolution host replays + `camera_dev/regression_gate.py` | Physical scene evaluation |
| Alignment | Even-pixel & phase-safe translation (`computational/cfa_registration.py`, `omega_studio.py`) | Sprint 16–24 synthetic tests + `computational/test_hardening_fixes.py` | Odd-pixel, subpixel, rotation, scale, parallax |
| Sensor defects | Transient impulse consensus + per-frame `defect_mask` (`computational/cfa_inverse.py`) | Sprint 22 host tests + `computational/test_hardening_fixes.py` | Persistent defect calibration |
| Capture guidance | Preview sharpness, motion, AF, level filter and wheel guard (`AlphaLevelFilter.java`, `AlphaWheelGuard.java`) | Sprint 11–12 host tests + `tests/AlphaGroupsCDTest.java` | Physical hit-rate trials |
| Desktop processing | Python computational modules (`cfa_inverse.py`, `omega_studio.py`, `omega_calibrate.py`) | 259+ Python tests (`camera_dev/quality_baseline.json`) | Unified professional workspace and broader registration |

> **Traceability note:** `REQUIREMENT_TRACEABILITY.csv` (1,547 rows) currently tracks 894 `planned`, 410 `unassessed`, 237 `policy recorded`, and 6 host-verified/partial/blocked entries (see `REQUIREMENT_RECONCILIATION.md`). Unassessed entries require a dedicated file-level audit before claiming completion.
