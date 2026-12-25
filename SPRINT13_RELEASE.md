# Sprint 13 · Local motion and sharpness stability

Android version `1.0-sprint13`, version code `114`. Target Sony ILCE-7M2 firmware 4.01.

In **Alpha scope → Sharpness and motion**, the center patch is compared with the translation agreed on by at least three peripheral patches. A confident difference can prompt a faster shutter even against a stationary background. The center patch represents whatever is framed under it. Preview timing and alignment remain advisory.

The center sharpness score normalizes fine detail per edge so a few strong edges carry less weight. A three-reading median suppresses isolated spikes. Missing detail and preview discontinuities reset the filter. Compare readings with the subject centered and framing held steady.

Host regressions cover a moving center against a still background, a uniform pan, missing detail, and a transient sharpness spike. Camera profiling, firmware 4.01 RAW comparison, and paired camera trials remain pending.
