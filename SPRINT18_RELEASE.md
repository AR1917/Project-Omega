# Sprint 18 · RAW sample map and geometric screening

Android version `1.0-sprint18`, version code `119`. Target Sony ILCE-7M2 firmware 4.01.

The live processing overlay displays the 5 × 5 primary RAW sample grid after screening. Green means that retained candidates agree at the sampled positions, amber marks sampled disagreement that needs local screening, and gray indicates a single-reference fallback. The grid is a pre-write estimate. It does not describe unsampled pixels or guarantee which pixels will be averaged at full resolution.

When the four-pixel Bayer-safe translation search cannot resolve a candidate, confident tile matches can support a rotation or uniform scale-change diagnosis. Strong geometric disagreement keeps that candidate out of the RAW Mean merge and appears in the log. The gate requires a match margin, spatial coverage and low fit residual. Scale change can be consistent with focus breathing, but the measurement does not identify its cause. Rotation and scale correction by resampling RAW pixels remain open.

The host tests exercise translation, rotation, scale, ambiguous matches, and warning retention in the preview grid. Firmware 4.01 profiling and power-loss trials remain pending. For threshold calibration, use untouched same-exposure RAW bursts of a tripod-mounted flat target, a controlled rotation, a focus sweep of a fixed target, and a moving subject over a static background. Retain each single-frame reference and the exact firmware, lens, exposure and candidate APK hash. Compare retained-frame counts and local disagreement against full-resolution ghosting and detail retention. Use a spare card and an expendable export for any interruption trial.
