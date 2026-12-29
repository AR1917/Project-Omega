# ALPHA UNLOCKED engineering instructions

Target the Sony ILCE-7M2 firmware 4.01 and still photography. Maximize genuine photographic quality within measured hardware limits. Keep the camera independently usable and its factory protections intact.

Preserve original RAW files byte for byte. Use separate outputs, non-destructive edits, file hashes, staged writes and recoverable checkpoints. Never install an experimental APK, change firmware or bootloaders, write undocumented hardware controls, disable safety protections, or delete camera photographs without explicit approval.

Measure quality against a recorded baseline using multiple scientific metrics and deterministic local tests. Protect existing regressions, Bayer phase, clipping limits, detail and motion boundaries. Never fabricate results or label a software-tested capability as physically verified. Label external processing, experimental features, hardware limits, and missing evidence accurately.

Build a shared universal registration capability for handheld images, including partial overlap and parallax where evidence supports it. Reuse it across fusion, HDR, stacking, overlay and panorama work. Preserve the reference perspective and mask regions that cannot be registered reliably.

Maintain MASTER_REQUIREMENTS.md, REQUIREMENT_TRACEABILITY.csv, FEATURE_MATRIX files, PROJECT_STATE.json and NEXT_TASK.md. Track every feature and requirement through implementation, tests, benchmarks and physical validation. Prioritize measured image quality, then the dependent architecture and roadmap. Commit frequent validated checkpoints with source and artifact hashes, limitations and the next task.

Conserve ChatGPT Plus usage. Read targeted files, use deterministic local scripts for tests and benchmarks, reuse dependencies, avoid redundant builds and research, and avoid polling Codex in a loop. Review licenses and resource costs before adopting models or dependencies.

## Strict Non-Regression Policy (Mandatory for ALL AI Agents)

**You may ONLY improve the repository. Even a minute sacrifice from the previous version is NOT acceptable.**

- Every commit, refactor, or feature from any AI agent or contributor must be **monotonically non-regressing** across image quality (RMS DN, phase RMS, MTF50, false-chroma RMS), safety invariants, test coverage/counts, and passing status.
- **Never** relax thresholds, weaken safety guards, delete or skip tests, or loosen `camera_dev/quality_baseline.json` to make a change pass. Only tighten `camera_dev/quality_baseline.json` when metrics strictly improve.
- **Required verification before pushing:**
  1. `python -m pytest -q` (must pass with count `>= min_python_tests` in `camera_dev/quality_baseline.json`).
  2. `sh test.sh` (all Java host contract tests must pass with zero failures).
  3. `python camera_dev/regression_gate.py` (must exit 0 — zero metric regression against `camera_dev/quality_baseline.json`).
- If a proposed change trades a small regression in one metric for a gain in another, **reject or redesign it** until every tracked metric is equal or better than the previous version.

