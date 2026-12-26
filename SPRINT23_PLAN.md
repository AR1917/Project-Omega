# Sprint 23 · RAW fidelity and camera validation

Baseline is Sprint 22, commit `1bd51e0`. Target is the Sony ILCE-7M2 on firmware 4.01.

| Work | Acceptance evidence |
|---|---|
| Dark bursts with exposure drift | Improve on Sprint 22’s 17.65 DN RMS and beat Sprint 21’s 14.31 DN on the full-resolution 967 mixed replay. Record each scene, including identity, clipping, motion, and noise controls. |
| RAW alignment and moving regions | Test odd-pixel translations, rotation, and scale changes consistent with focus breathing. Compare against known synthetic transforms and single-frame references. Preserve Bayer phase, protected highlights and image margins. Keep the reference in regions with ambiguous registration or moving subjects. |
| Persistent sensor defects | Derive a sensor-coordinate map from repeated calibration captures. Require repeatability across captures and reject maps with incompatible geometry or calibration. Check persistent hot and dead sites, clean detail, and false positives. |
| Firmware 4.01 and SD card validation | Pin the candidate APK hash. Verify untouched compressed and uncompressed ARWs against LibRaw. Record launch and exit, memory, processing time, and interrupted-write recovery on a spare card. |
| Capture guidance | Run paired trials for shutter advice, autofocus repeatability, subject tracking and eye guidance. Use captured RAWs to score motion blur and focus accuracy. Record lens, exposure, scene, and firmware alongside the originals. |

Keep the camera profile deferred. Any remaining camera trials must be listed as pending in the checkpoint. Use the existing camera validation runbook and the physical evidence manifests in `camera_dev/DEVELOPMENT.md`.

## First implementation checkpoint

Exposure matching now allows bounded random scatter when testing whether tile brightness agrees with the estimated gain. The targeted 6024 × 4024 replay on the 967.arw-derived burst reduced RMS error from Sprint 22’s 17.65 DN to 6.30 DN with all five inputs retained. The [targeted replay](camera_dev/evidence/sprint23-dark-burst-replay.json) measures error against the selected reference exposure and also reports error on a common scale. All 47 Java suites passed. The full replay, reproducible APK build, remaining implementations, and physical trials are separate acceptance checks.
