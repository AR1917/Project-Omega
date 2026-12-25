# Sprint 15 · RAW Mean agreement and visibility

Android version `1.0-sprint15`, version code `116`. Target Sony ILCE-7M2 firmware 4.01.

RAW Mean checks up to 41 regions with an offset grid on supported image sizes. For bursts of up to 24 frames, it chooses the reference with the most compatible neighbors, breaking ties by detail score. Each retained frame must agree directly with that reference. Larger bursts use the Sprint 14 sharpest-reference rule to bound memory and pairwise work.

The completion message shows the retained frame count or names the fallback single frame. The log records the sampled comparison reason for rejected frames. A region disagreement can reflect motion, alignment, or exposure. Full-frame coverage and firmware 4.01 calibration remain pending.
