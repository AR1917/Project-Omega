# Sprint 19 · Actual RAW contribution map

Android version `1.0-sprint19`, version code `120`. Target Sony ILCE-7M2 firmware 4.01.

After RAW Mean successfully publishes its DNG, the live-view overlay shows a final 5 × 5 contribution map for twelve seconds. Each cell shows the minimum and maximum number of source frames that contributed to the pixels in that sensor region. Gray indicates reference-only pixels, green indicates merged pixels, and amber indicates a mix of both. The earlier sampled grid remains visible during processing as a pre-export estimate. The final map counts the full stored sensor image, including the reference-only margins outside aligned overlap.

The processing log records the number of reference-only and merged pixels. In the locally screened path it also counts boundary pairs two samples apart along the sensor axes, preserving CFA phase. The reported mean and peak differences measure the change introduced at these transitions relative to the reference RAW. They are sensor-code diagnostics, not judgments about visible seams in a developed image.

Host fixtures verify that repeated row requests do not double-count, that boundaries on both axes use like CFA phases, and that an edge already present in the reference does not inflate the seam metric. The end-to-end local-motion fixture checks the report against actual merged rows. The report measures the boundaries produced by the RAW Mean blend. Firmware 4.01 camera trials, threshold calibration and perceptual seam assessment are pending.
