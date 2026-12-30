# HH-0101 through HH-0600 execution checkpoint

The requested numbers are ledger action IDs, spanning M011 through M060. This checkpoint advances parts of M011 and M060. It leaves all acceptance statuses unchanged pending the task-specific evidence required by the ledger.

| Actions | Host evidence | Still required |
|---|---|---|
| 0103–0106 and 0109 | Per-tile Bayer phase occupation, periodic duplicate suppression, singular values and greedy observation selection. The synthetic evidence file camera_dev/evidence/hh0101-cfa-sampling.json shows a well-supported tile and a tile with one unsupported phase. | Measured shifts, local support from real matched bursts, and optical validation. The condition number describes a four-frequency sampling matrix. |
| 0591–0600 | Duration-weighted ND integration is available in Studio. The CLI preserved the reference outside overlap and tests measure the observed-duration confidence. | Source timing calibration, temporal gaps, moving highlights, and real-scene comparisons remain open. |

Run python -m computational.cfa_sampling_report observations.json with an array shifts_yx in sensor pixels and weights shaped tile × frame × four Bayer phases. A zero weight denotes excluded evidence. The output estimates geometric coverage. It cannot verify added resolution.

For already aligned linear TIFFs run omega-studio nd products a.tiff b.tiff --aligned --durations 1 3. Use actual observed durations in seconds. Each pixel is normalized over its available observations. The confidence TIFF reports the fraction of requested weight that reached that pixel. Missing time intervals are excluded. Existing unweighted ND behavior is preserved when durations are omitted.
