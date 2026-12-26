# Sprint 21 · Graduated RAW seam feathering

Android version `1.0-sprint21`, version code `122`. Target Sony ILCE-7M2 firmware 4.01.

RAW Mean now introduces a candidate gradually over the first three accepted Bayer pairs next to a rejected region. The candidate contributes at one-quarter, one-half, and three-quarter weight before reaching full weight. A rejected region uses the accepted contributions already available for that region. The same three-step ramp applies above and below a rejected region, and a decode-band halo preserves it across band boundaries.

The saved `.dng.merge.tsv` report advances to schema version 2 and includes `feathered_pixels`. This counts output pixels where at least one contributing candidate used a reduced positive weight. The contribution map still counts the number of frames per pixel.

In the controlled fixture, the maximum measured reference-to-merge boundary step drops from 33 to 20 RAW code values. Host checks cover all three horizontal weights, the decode-band transition, reference preservation, report content, and collision handling. Visual seam quality, memory and throughput on firmware 4.01 remain pending.
