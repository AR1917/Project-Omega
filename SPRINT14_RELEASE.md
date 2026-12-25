# Sprint 14 · Guarded RAW averaging

Android version `1.0-sprint14`, version code `115`. Target Sony ILCE-7M2 firmware 4.01.

The RAW Mean processor scores detail in 25 sampled sensor regions. It uses the highest-scoring frame as the reference, then checks each candidate for detail loss and pixel disagreement in individual regions. This can reject misalignment, local movement, and incompatible exposure changes. If no other frame passes, the processor exports the reference frame as a single-frame DNG with its metadata. The source ARWs remain available. Processing logs record the reference filename and retained frame count.

Use RAW Mean for fixed-exposure bursts. Sparse screening can miss motion outside the sampled regions, and the provisional thresholds still need camera trials. The quality gate applies to Mean. Sum, maximum, and focus stacking retain their existing behavior.

Host fixtures cover averaging aligned frames, rejecting translation and local movement, selecting a sharper fallback, cancellation, and source integrity. Firmware 4.01 RAW comparison and camera trials remain pending.
