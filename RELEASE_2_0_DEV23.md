# DEV23 — Intelligent Capture and Detail Protection
Parent DEV22; baseline 142 Python tests independently rerun. Final 147 Python tests passed; Java regression rerun.
1. Motion budget estimates native pixel displacement during exposure from measured preview displacement, timing, resolution and supplied uncertainty. Constant velocity and matched FOV assumptions; no actual motion detection or camera control.
2. Local green-channel gradient energy corrected for supplied independent noise variance; reports clipping and grid location. Texture and demosaicing correlations confound focus measurement. No automatic selection.
3. Thin-lens depth of field and Airy diameter estimates for user-selected focal lengths/apertures. Default 5.97 um pitch, 2 pixel circle of confusion, 550 nm wavelength; no measured lens-specific MTF or field curvature.
4. Exact RAW development replay compares entire recorded settings, versions, input and output hashes. Mock backend tested; real ARW/rawpy not validated.
5. Full 6000x4000 synthetic benchmark of focus diagnostics, with elapsed time and tracemalloc peak; not RSS, macOS or camera performance. See JSON log.
All new functions are opt-in desktop Python diagnostics. No camera integration or changes to existing default processing. No genuine photographic improvement claimed. Next: real fixture intake, capture-side integration with verified preview geometry, local focus repeatability, lens calibration evidence, reproducible end-to-end validation.
