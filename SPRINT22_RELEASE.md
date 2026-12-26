# Sprint 22 · RAW Mean fidelity

Android version `1.0-sprint22`, version code 123. Target Sony ILCE-7M2 firmware 4.01.

RAW Mean now ranks detail by agreement between neighboring gradients and selects a reference using symmetric voting. For stacks of up to 24 inputs, it can fit modest exposure differences across all four Bayer phases, protect highlights from uncertain scaling, and screen isolated transient outliers. Replacing a reference outlier requires at least two agreeing alternate frames and local spatial support. Persistent defects and ambiguous cases may remain. Alignment reuses expanded sample windows. The final overlay and TSV report effective frame count and modeled RMS noise under an independent, equal-variance noise assumption.

| Host replay | Sprint 21 | Sprint 22 |
|---|---:|---:|
| Sharper input missed in 2,400 simulated rankings | 1,474 | 3 |
| Band reads per complete 41-tile shift search | 216 | 9 |
| Full-resolution RMS error, controlled exposure drift alone | 12.94–71.34 DN | 0 DN |
| Full-resolution RMS error, injected transient outliers | 54.77 DN | 3.85–4.56 DN |

All 110,700 alignment samples matched across three older-firmware Sony ARWs. The full-resolution DNG replay used five derived inputs per scene with a 24 MiB host Java heap. Two mixed noise and drift cases improved. The dark 967.arw mixed case rose from 14.31 to 17.65 DN relative to the reference exposure. Several injected outliers remained in each full-resolution impulse case, with a peak error of 6,000 DN. Replay scripts and per-case data are included. Physical firmware 4.01 compatibility, visual quality, memory and throughput remain pending.

Host verification passed 47 Java suites and 183 Python tests. Two clean unsigned APK builds matched byte for byte and the debug APK passed legacy Android v1 signature verification.
