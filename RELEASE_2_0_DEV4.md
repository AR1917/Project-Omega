# DEV4 — reconstruction and calibration
Based on DEV3, all previous source retained. New optional desktop module computational/reconstruction.py with tests in test_reconstruction.py.
- Translation-only phase correlation, confidence rejection; fractional shift accuracy not independently validated.
- Confidence-weighted 2x grid reconstruction with support map; static equal-exposure inputs, no true resolution guarantee. Unsupported pixels interpolated.
- Bounded Richardson-Lucy deconvolution, symmetric measured PSF required; can amplify noise and create artifacts.
- HDR disagreement mask and whole-reference fallback when reference RGB is usable. Motion in clipped reference regions remains unresolved.
- Conservative neutral-candidate white balance; reject uncertain candidates; colored scenes can fool estimator.
- Approximate thin-lens focus distance plan, default 0.012 mm circle of confusion, 50% overlap, 64-frame cap. No focus motor integration.
- Measured lateral CA profile interpolation, exact lens identifier, no extrapolation. No real GM II or 50mm calibration supplied.
- Explicit single-image desktop pipeline with optional CA, AWB, deconvolution; no file writes. Not a unified capture or native processing pipeline.
Pending: focus halo suppression, highlight color reconstruction, actual subpixel accuracy validation, full Android build, camera integration, memory/performance profiling and real photographic benchmarking. Full-frame desktop memory usage may be high. No firmware modification or new camera-side code.
Run ./test.sh and (cd computational && python -m unittest discover -q). Synthetic tests only.
