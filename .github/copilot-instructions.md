# GitHub Copilot & AI Agent Instructions — Project Omega

Follow [AGENTS.md](../AGENTS.md) strictly on every edit, refactor, or PR.

## Mandatory Non-Regression Rule

- **Only improve** over the previous version. **Even a minute sacrifice** in image quality (RMS DN, phase RMS, MTF50, false-chroma RMS), safety invariants, or test coverage/counts is **not acceptable**.
- Never weaken safety checks, skip/delete tests, or loosen `camera_dev/quality_baseline.json` to make a change pass. Only update `camera_dev/quality_baseline.json` to record strictly better numbers.
- Before completing any change, verify all three gates pass:
  1. `python -m pytest -q`
  2. `sh test.sh`
  3. `python camera_dev/regression_gate.py`
- Preserve original RAW files byte for byte and never claim host-tested software changes are physically verified on camera hardware.
