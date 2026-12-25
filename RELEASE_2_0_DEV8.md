# DEV8 — optional measured sensor calibration

Enhanced, Detail and Clean TIFF conversions now look for a sidecar named exactly `<original filename>.alpha-cal` next to the source RAW (for example `DSC01234.ARW.alpha-cal`). No sidecar means unchanged processing. Standard TIFF, DNG and ordinary capture are unaffected. An invalid sidecar aborts enhanced conversion before creating output; remove/rename it or select standard conversion to recover. No firmware changes.

UTF-8 plain text format, exact header lines:

```
ALPHA-CAL-1
ILCE-7M2
WIDTH HEIGHT WHITE
CFA0 CFA1 CFA2 CFA3
BLACK0 BLACK1 BLACK2 BLACK3
# optional measured records (examples only, not camera calibration)
R 2 100
C 3 50
P 4 2
```

Replace uppercase placeholders with actual decoder metadata, separated by single spaces. Coordinates are zero-based in the full decoded CFA, not cropped RGB. R/C values are signed additive offsets in decoded sensor units, subtracted from samples; P lists a known defective pixel x y. Use only offsets measured from appropriate dark frames, avoiding double-counting row and column bias. No automatic dark-frame estimation or arbitrary scene-derived banding correction. Defects use non-defective, non-saturated same-CFA-phase horizontal neighbors and vertical neighbors if needed; if none exist the pixel remains unchanged. Saturated non-defect samples are not altered. Profile compatibility checks model, geometry, white/black levels and CFA; it does not authenticate serial number, ISO, exposure time or temperature. The operator must supply a profile measured for the specific camera and exposure conditions. No default calibration supplied.

Limits: 256 KiB profile, 4096 defects, 8192 pixels per dimension, bounded signed offsets. Two additional raw-width integer buffers and row/column offset arrays (approximately 88 KB for 6000 x 4000, excluding defect maps, padding and parser overhead). Defect rows may require additional decoder reads. No camera performance or image-quality measurements yet.

Offline checks: 175 Java checks, 61 Python tests, total 236. Synthetic TIFF fixture only. Android APK compilation and physical testing pending. Lens profile loading, lens distortion/vignetting/chromatic aberration on camera, ISO-dependent processing, full per-pixel dark subtraction and automatic memory budgeting remain pending. Existing desktop lens algorithms retained.
