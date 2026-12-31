# Feature matrix

| Capability | Current implementation | Evidence | Remaining work |
|---|---|---|---|
| Sony ARW decoding | Java compressed and uncompressed paths; `computational/verified_arw.py` | Sprint 9/24 parity (`camera_dev/evidence/omega-decoder-parity.json`) | Camera throughput |
| DNG export | Standalone camera app (`AlphaStagedExport.java`, `AlphaSafeWrite.java`) | Sprint 23 host build + `tests/AlphaSafeWriteExportTest.java` | Physical install and export trial |
| RAW Mean | Guarded fusion, exposure matching and diagnostics (`computational/omega_pipeline.py`) | 21 full-resolution host replays + `camera_dev/regression_gate.py` | Physical scene evaluation |
| Alignment | Even-pixel & phase-safe translation (`computational/cfa_registration.py`, `omega_studio.py`) | Sprint 16–24 synthetic tests + `computational/test_hardening_fixes.py` | Odd-pixel, subpixel, rotation, scale, parallax |
| Sensor defects | Transient impulse consensus + per-frame `defect_mask` (`computational/cfa_inverse.py`) | Sprint 22 host tests + `computational/test_hardening_fixes.py` | Persistent defect calibration |
| Capture guidance | Preview sharpness, motion, AF, level filter and wheel guard (`AlphaLevelFilter.java`, `AlphaWheelGuard.java`) | Sprint 11–12 host tests + `tests/AlphaGroupsCDTest.java` | Physical hit-rate trials |
| USB offline workflow | Simulated session, readiness/reconnect, Live View, controls, adaptive burst and verified importer handoff | `camera_dev/test_omega_usb_offline.py` | Native API and physical validation |
| Desktop processing | Python computational modules (`cfa_inverse.py`, `omega_studio.py`, `omega_calibrate.py`) | 259+ Python tests (`camera_dev/quality_baseline.json`) | Unified professional workspace and broader registration |
| USB tether capture | Persistent native-session candidate; bounded serial capture, staged verification, failure journal | Focused host tests with simulated camera and mocked native API; see `docs/OMEGA_USB_RELIABILITY.md` | macOS binding and five-frame physical validation pending |

> **Traceability note:** `REQUIREMENT_TRACEABILITY.csv` (1,559 rows) has `0` `unassessed` rows: 1,045 `planned`, 250 `host_contract, physical_verified=false`, 237 `policy recorded`, 17 `historical baseline recorded`, 4 `pending_physical`, and 6 host-verified/partial/blocked entries (enforced by `camera_dev/check_requirements_trace.py`).
