# DEV24 — Precision Capture Validation
Parent DEV23; 147 baseline Python tests rerun; 153 final Python tests passed, Java regression exit 0.
1. Explicit local ARW fixture intake using metadata and actual decoder dimensions, with duplicate hashes rejected. Mock backends only tested.
2. ROI-aware motion budget handles separate horizontal/vertical scales and displacement uncertainty; caller must verify geometry, rotation and timing.
3. Repeatability diagnostics on 3–16 distinct matched frames report median and relative median absolute deviation by region; no automatic focus selection. Static scene and matched exposure are caller responsibilities.
4. Repeated slanted-edge MTF50 evidence bound to exact patch file hashes and explicit lens identity. Synthetic edges only; not a certified optical measurement, and patch provenance and geometry are supplied by caller.
5. End-to-end fixture validation with both development replays and staged review packages; no publication until all replays pass, rollback on ordinary publication errors (not crash-atomic). Existing outputs never overwritten.
CLI: from computational, `python capture_validation.py intake /path/to/fixtures a.arw b.arw > /path/to/fixtures/manifest.json`; then `python capture_validation.py validate /path/to/fixtures/manifest.json /path/to/new/reviews --approve-experimental`. Requires local rawpy and ExifTool. No real ARW fixtures available/tested; no macOS or camera validation. No change to existing default processing or camera code. No real image-quality gain claimed.
