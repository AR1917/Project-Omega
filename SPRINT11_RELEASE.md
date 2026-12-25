# Sprint 11 · Sharpness and motion

Android version `1.0-sprint11` with version code `112`. Target Sony ILCE-7M2 firmware 4.01.

Select **Sharpness and motion** under Alpha scope. The center reading compares fine and broad edges on the processed JPEG preview. Compare readings on the same subject, framing, and lighting while adjusting focus. The scope waits for sufficient edge detail before showing a score.

The scope estimates preview translation across multiple regions. Matching rejects flat, ambiguous, stale, and out-of-range pairs. A conservative faster-shutter suggestion compares the current shutter setting with the focal length and the observed preview shift. Frame shifts are shown in preview pixels. Capture controls and physical shutter decisions stay with the photographer.

Host regressions cover sharp and blurred edges, known displacement, brightness shifts, scene cuts, blank and borderline inputs, and shutter advice. Both unsigned clean builds matched and the debug APK passed Android v1 signature verification. Controlled camera trials, sensor timing, RAW geometry, and on-camera blur performance remain pending. See [SPRINT11_CHECKPOINT.json](SPRINT11_CHECKPOINT.json).
