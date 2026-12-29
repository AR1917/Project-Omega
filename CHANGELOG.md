# Changelog

Sprint 24 preparation incorporated the Project Omega master specification, persistent project index, and two uploaded firmware 4.01 RAW decoder fixtures. No camera application code was changed in this preparation checkpoint.

Host-only hardening of the experimental studio stack: `omega_studio.combine` now preserves finite reference values for uncovered regions instead of emitting NaN or raising in `focus` mode, validates inputs, and rejects degenerate global transforms; `omega_calibrate.profile` rejects clipped darks; three regression tests added. See `camera_dev/evidence/studio-support-hardening.json`. All strict non-regression gates pass; camera-side validation remains pending.

Follow-up fix: partially supported pixels where the reference frame is invalid but other frames are valid now use the mean of valid samples in `focus`/`clean`/`hdr` fallbacks instead of black `0.0`; regression test added.

Portability fix: `camera_dev/repo_health.py` now reports `head`/`branch` as `unknown` when `.git` is absent (for example GitHub tarball snapshots), so full host verification passes outside a Git checkout. Regression test added; host-only.
