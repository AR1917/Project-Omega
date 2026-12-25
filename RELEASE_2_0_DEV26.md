# DEV26 — Capture accuracy and optical intelligence
Parent DEV25. Baseline 158 Python tests passed. Final 163 passed, Java suite exit 0.
1. session_evidence.session checks exact EXIF camera/lens/focal length/aperture/shutter/ISO, distinct RAW hashes, root containment and source integrity. Scene identity is operator attestation only; simulated ExifTool tests.
2. regional_alignment checks five disjoint native patches, rejects insufficient contrast or displacement without resampling. Default 96px patch; inherits provisional DEV25 thresholds. Does not prove global geometry.
3. Actual host JVM/Python parity test compiles existing AlphaPreviewGeometry and compares three valid geometries to 1e-12 tolerance. Not live preview validation.
4. optical_uncertainty replays lens evidence and reports descriptive SD, MAD and observed range; no confidence interval or systematic uncertainty claim.
5. evidence inventories six hardware-test stages with root-contained, distinct nonempty log files and hashes. Operator outcomes are not independently verified; never marks hardware validated.
Initial test failed because outside-path fixture did not exist; corrected fixture to exercise containment rejection. Both logs retained. No default or firmware changes. No real ARW, full Android build, macOS or physical camera validation. No photographic gain established.
