# Quality preview (after RC2)
Not final firmware or installable APK. RC2 camera code unchanged. New optional desktop detail.py library provides noise-gated luminance sharpening with local extrema bounds and a translation-only 2x shift-and-add prototype. The latter requires externally calibrated shifts; no automatic shift estimation, optical validation or motion rejection is provided in this function. Synthetic interleaved samples demonstrate reconstruction, not real camera resolution. Existing stack.py CLI unchanged. RAW decoding and color calibration remain unvalidated. No native patches.

## Release gates
- RC3: validate ARW decoding, color/black level and noise on real images; detail filter prototype added.
- RC4: validate subpixel registration and real optical detail; shift-and-add prototype added.
- RC5: probe supported focus APIs on ILCE-7M2 4.01; no native AF changes.
- RC6: measure lens-specific focus and distortion; no calibration data yet.
- RC7: test HDR and focus bracketing capture, alignment and motion; existing desktop HDR prototype only.
- RC8: integrate verified capture modes; not done.
- RC9: compile Android app, inspect APK and test on camera. Compare stock and app using same lens, tripod, exposure, lighting and RAW converter. Test at 24/35/50/70 mm, f/2.8 and f/5.6, ISO 100/800/3200/6400. Measure slanted-edge MTF50, flat-patch noise, clipping, focus keeper rate (at least 30 trials per condition), and color error using a calibrated target. Check original files and stock operation. Keep factory thermal safeguards. Do not install before APK review.
- Final: only after all required gates pass.

Tests: 72 Java checks and 12 Python tests passed in container. No Android SDK build or physical camera tests. New functions are optional desktop library functions, not integrated into camera or CLI.
