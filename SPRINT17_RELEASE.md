# Sprint 17 · Local RAW merge protection

Android version `1.0-sprint17`, version code `118`. Target Sony ILCE-7M2 firmware 4.01.

RAW Mean checks aligned sensor data in regions of up to 16 columns by two rows for bursts up to 24 frames. A candidate can still contribute to static areas even if it disagrees with the reference elsewhere. In areas where candidates are excluded, only the reference and agreeing frames contribute. The comparisons preserve Bayer phase, and borders outside the shared area retain the reference pixels.

The screening log distinguishes widespread brightness shifts from sampled disagreement and reports local exclusions. This is a fixed-exposure merge. Widespread level changes are rejected. Translation recovery searches even-pixel offsets up to four pixels on each sensor axis and still requires a clear match. Rotation and scale correction require additional work.

The processing display shows the reference and retained frame count before writing. A visual map of reference and merged regions remains open.

Export files are staged in a named hidden directory on the destination filesystem. Successful writes are published by rename, existing outputs are protected, and normal cancellation cleans up the staging directory. A power interruption can leave a recognizable `.alpha-pending-*` directory and, during the brief name reservation, an empty destination file. Power-loss behavior requires camera testing.

Host fixtures cover aligned merging, local motion rejection with averaging elsewhere, widespread level-change classification, four-pixel alignment, and staging, filename collision and cancellation. Firmware 4.01 calibration requires paired original bursts and camera measurements.
