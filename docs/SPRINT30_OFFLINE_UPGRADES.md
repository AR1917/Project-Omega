# Sprint 30 offline upgrades

The numbers follow the submitted 54-item list. Host evidence covers the exercised fixtures. Sony sensor and lens calibration and camera-side operation remain pending.

| Items | Status and evidence |
|---|---|
| 1 | Experimental box integration and supplied differential PSF. The noiseless point-lattice benchmark improves at two frequencies and regresses at the highest. Pixel-integrated camera references still need validation. |
| 2 | Keep calibrated noise opt-in. Measured ILCE-7M2 dark and flat sequences are still needed. |
| 3–5 | Opt-in Charbonnier correction prior, four phase ceilings, and phase/tile convergence reports. |
| 6 | Vectorized sampling and OpenCV PSF filtering. Full-frame runtime and peak memory gains remain unmeasured. |
| 7 | 66 cases across 11 synthetic scenes, three seeds and two shifts. Six RMS regressions. |
| 8–9 | Experimental directional detail fusion and optional source confidence, fallback and rejection maps. Diagonal zipper qualification is pending. |
| 10 | Shared MTF and false-chroma metrics added for experimental CFA outputs. Demosaic and sharpening comparison remains open. |
| 11–13 | Reconstruction numeric input validation, finite and representable refinement output, and exact integer reference for shadow precision. Physical exposure calibration still relies on metadata. |
| 14–16 | Brown–Conrady profile interpolation, radial CA fitting and tile shifts, and Poisson–Gaussian fitting with R² checks. Real lens chart validation remains pending. |
| 17–20 | Multi-orientation slanted-edge MTF, CIEDE2000 and RGB ratio error, ramp artifact metrics, and independent quality limits. |
| 21 | Added overlap, RMS and holdout-tail limits. Real pair measured in pair-626-627-radiometry.json. |
| 22–23 | Existing quadratic subpixel estimate cross-checked with LK on green proxies and reported locally. Phase-peak sinc refinement and application of the local field remain open. |
| 24 | Gain/offset and local sharpness diagnostics. The real pair still had zero reliable overlap at the current confidence threshold after normalization. |
| 25–28 | Exposure and confidence or defect weighting, confidence TIFF, strip processing, CLI overlap/condition limits, and embedded TIFF provenance. Decoded aligned frames remain in memory. |
| 29–32 | Overlap/feather limits, pairwise cylindrical and spherical projection, precision-preserving TIFFs, and optional pyramid blending. Multi-frame projection and canvas expansion remain open. |
| 33–34 | Opt-in focus-breathing alignment and median-smoothed focus labels. |
| 35–38 | Explicit zero-aggression check, geometry undo/redo, synchronized TIFF and bundle review, and pipeline HTML crop reports. GUI smoke testing remains pending. |
| 39–41 | Four Bayer layouts for matching crops, explicit inverse workspace budget, and exclusive staged directory publication. Automatic free-RAM detection and whole-job memory limits remain open. |
| 42–45 | Persistent dark and weak flat-response masks, EXIF checks, row-wise optical black tracking, and existing finite/positive calibration guards. |
| 46–48 | LibRaw white-balance provenance, exclusive RAW import publication, and hash-verified ordered stack manifests. Full MakerNote extraction remains open. |
| 49 | Schema 1 reason identifiers distinguish shared duplicate failures and component-specific backend or registration failures. Desktop reports expose the codes. Camera HTTP integration remains pending. |
| 50 | Partial. Additional RAW range and finiteness checks. A complete helper-by-helper audit remains open. |
| 51–53 | Camera hash-only verification, bounded backoff for transient transfers, and strict metric comparison with direction flags. |
| 54 | Wheel and console scripts. All 268 host Python tests passed with the declared minimum dependencies on Linux and Python 3.12, and LibRaw imported the real pair with white-balance metadata. |

## Reproduce the evidence

    python computational/benchmark_area_footprint.py
    python computational/benchmark_low_band_qualification.py

Both benchmarks use generated scenes. The area benchmark models point samples on the latent grid and analytic box integration for observations. The low-band benchmark compares synthetic RAW RMS to known truth. The real pair reports support and disagreement without estimating absolute reconstruction error.

For CFA runs, use the solver diagnostics option to record per-phase or tile convergence. The memory budget option estimates inverse workspace. The studio and calibration help commands list the new inputs and export options.
