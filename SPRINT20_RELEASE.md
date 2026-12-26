# Sprint 20 · RAW seam feathering and saved merge report

Android version `1.0-sprint20`, version code `121`. Target Sony ILCE-7M2 firmware 4.01.

In RAW Mean, a candidate's weight tapers on the accepted side of a rejected region. The nearest Bayer pair receives half the usual candidate weight, including across adjacent decode bands. A rejected region retains reference pixels and any contributions from other candidates that passed its own check. Reports still count each contributing frame once, including half-weight contributors.

Each published RAW Mean DNG is accompanied by a UTF-8 `.dng.merge.tsv` report in the same directory. It contains the reference filename, rejected filenames and reasons, source and retained counts, reference and merged pixel totals, same-CFA boundary metrics in RAW sample units, and the 5 × 5 final contribution grid. The report is staged before publishing. Existing report files are preserved, and a report failure leaves the completed DNG available with a warning.

The host fixture measures the boundary step for a controlled static offset. Feathering reduces the step from 50 to 33 RAW code values while preserving the rejected sample values. Host tests also cover cross-band feathering, report content and collision handling. Visual seam quality, throughput and power-loss behavior on firmware 4.01 still need camera trials.
