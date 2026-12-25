# DEV25 — Optical Precision and Capture Reliability
Parent DEV24. Baseline 153 Python tests passed; final 158 passed; Java regression exit 0 including four new geometry assertions.

1. Proposed controlled capture protocols for the 24–70 GM II (60 captures) and 50 F1.8 (18 captures), three repeats per setting, center and corners. Not measured optical profiles.
2. Native-pixel green-channel patch alignment gate with forward/reverse phase correlation, closure and Pearson correlation; guarded focus repeatability rejects failed checks without resampling. Provisional thresholds: 0.25 pixel, 0.65 response, 0.90 correlation. 1 megapixel patch limit. Translation-only heuristic; matched exposure, scene and target remain caller responsibilities. Does not prove identical geometry or focus.
3. Lens evidence replay recalculates MTF50 and compares the entire prior record including patch hashes. Exact replay is backend-dependent, not proof of authenticated calibration.
4. Java AlphaPreviewGeometry pure helper estimates native-pixel displacement and uncertainty from explicit verified ROI and timing; rejects invalid/overflow inputs. Compiled and tested on host JVM, not connected to live preview or camera control.
5. Read-only readiness inventory checks local dependency presence, ARW hashes and distinct count. Does not authenticate or decode RAWs or certify dependency functionality.

Commands from computational: `python optical_validation.py protocol '24-70 GM II'`; `python optical_validation.py protocol '50 F1.8'`; `python optical_validation.py readiness /path/to/fixtures`.
No real ARW, macOS, full Android build or physical camera tests. Synthetic tests only. No default processing changes, no firmware modifications, no automatic image edits. Actual image-quality gains not established. Logs and readiness snapshot included.
