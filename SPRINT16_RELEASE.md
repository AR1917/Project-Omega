# Sprint 16 · Bayer-safe RAW alignment

Android version `1.0-sprint16`, version code `117`. Target Sony ILCE-7M2 firmware 4.01.

RAW Mean now tests nearby horizontal and vertical translations when a frame disagrees with the reference in the sampled regions of a burst of up to 24 frames. The search permits offsets of zero or two sensor pixels in either direction on each axis. A shifted candidate must pass the same detail and regional checks, with a clear match advantage over the alternatives.

Averaging uses the area common to every accepted frame. Outside that overlap, the DNG uses pixels from the selected reference frame at the original geometry. The log records accepted shifts and rejection reasons. Larger displacements, rotation, scale changes, and motion between sampled regions remain open. Tests cover Bayer phase, edge preservation and rejection of an unresolved shift. Camera performance and threshold calibration remain pending.
