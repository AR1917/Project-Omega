# Changelog

Sprint 24 preparation incorporated the Project Omega master specification, persistent project index, and two uploaded firmware 4.01 RAW decoder fixtures. No camera application code was changed in this preparation checkpoint.

Host-only hardening of the experimental studio stack: `omega_studio.combine` now preserves finite reference values for uncovered regions instead of emitting NaN or raising in `focus` mode, validates inputs, and rejects degenerate global transforms; `omega_calibrate.profile` rejects clipped darks; three regression tests added. See `camera_dev/evidence/studio-support-hardening.json`. All strict non-regression gates pass; camera-side validation remains pending.

Follow-up fix: partially supported pixels where the reference frame is invalid but other frames are valid now use the mean of valid samples in `focus`/`clean`/`hdr` fallbacks instead of black `0.0`; regression test added.

Portability fix: `camera_dev/repo_health.py` now reports `head`/`branch` as `unknown` when `.git` is absent (for example GitHub tarball snapshots), so full host verification passes outside a Git checkout. Regression test added; host-only.

Performance: `computational/cfa_inverse.py` memoizes the deterministic sampling operator across the four CFA phases when `channel_shifts` is None; output remains bit-identical and operator builds drop 4x (measured 1.12x default, 3.21x area-kernel speedup on 320x416). Added `computational/profile_fullframe.py` to measure stage time and peak RSS at configurable sizes, plus 4 tests. Host-only synthetic profile (1024x1536, 3 frames): full 2.46s, tiled 6.46s, peak 664 MB, max tile/full difference 4.6e-08 DN with 0 rounded differences. Full 6024x4024 profiling remains unmeasured.

Tiled follow-up: `reconstruct_tiled` now passes a call-scoped operator cache into `reconstruct`, reusing sampling operators across tiles that share patch shape and shift (bit-identical output; 6 tiles at 128x192 build 2 distinct operators, measured 1.21x faster on 512x768). Regression test added.

Studio HDR fix: `omega_studio.combine` now infers the integer saturation ceiling from the dtype and any observed full-scale value (10/12/14/16-bit stored in uint16) instead of hardcoding 65000. Clipped 14-bit reference highlights are excluded from the HDR merge so unclipped exposures are recovered (16383 @ 1x + 9000 @ 0.5x -> 18000). Regression test added; host-only synthetic.

Pull client fix: `camera_pull.download_verified` now recovers from a stale/corrupt `.part` resume prefix by retrying once from byte zero when hash verification fails, validates the camera SHA-256 format before comparing, and cleans up the part file on malformed hashes. Docstring corrected to match implemented endpoints (no preview fetch). Two regression tests added; host-only mock server.
