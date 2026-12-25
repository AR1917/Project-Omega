# DEV9 — optional optical calibration

Adds an explicit per-RAW `.alpha-lens` sidecar for enhanced TIFF modes. No profile means unchanged output; ordinary conversion ignores the sidecar. Invalid or incompatible profiles stop enhanced conversion before output creation; ordinary conversion remains available manually. No firmware changes.

## Profile format
UTF-8, max 32 KiB, max 256 records. Example format only (numbers below are identity gains, not measured lens coefficients):

```
ALPHA-LENS-1
ILCE-7M2
FE 24-70mm F2.8 GM II
0 0 6000 4000
24 2.8 0 0
70 2.8 0 0
```

Use exact original EXIF LensModel and actual RAW crop x y width height, not the illustrative values. Each record is focal length (mm), aperture (f-number), k1, k2. The gain is `1+k1*q+k2*q*q`, where q is the mean of squared normalized horizontal and vertical coordinates (0 center, 1 corners). Coefficients are nonnegative, sum <=2, giving at most 3x gain. Focal interpolation only between measured points at the exact recorded aperture (tolerance 0.0001); no extrapolation. A prime needs a point at its recorded focal length. The same format supports the FE 50mm F1.8 if its original EXIF identity is present. No measured coefficients supplied. Gain applied to linear RGB after matrix/clamping and before sRGB encoding. Correction can amplify noise and clip bright corners; does not recover missing photons. No per-channel, focus-distance or filter calibration yet. No lens metadata fallback from current mounted lens because it may differ from the lens used to capture the file.

## Verification
`sh test.sh`: 186 reported Java checks, including 11 new synthetic checks (profile absence, interpolation, radial gain, clipping, TIFF pixel change, RAW preservation, five rejected profiles). `cd computational && python -m unittest discover -q`: 61 tests. Full Android APK, actual Sony ARW, native camera performance and real optical improvement unverified. Distortion, chromatic aberration, lens-specific sharpening/deconvolution and automatic fallback remain pending. No additional full-image buffer. No automatic calibration acquisition.
