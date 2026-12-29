# AI Agent Instructions — Project Omega

Read and follow [AGENTS.md](AGENTS.md) before making any change.

## Non-Negotiable Rule: Zero Regression (Monotonic Improvement Only)

You may **only improve** this repository over its previous version. **Even a minute sacrifice** in image quality, safety, test count, or reliability compared to the previous version is **not acceptable**.

Before committing or pushing:
1. Run `python -m pytest -q` (no test deletions, skips, or failures).
2. Run `sh test.sh` (all Java host contract tests must pass).
3. Run `python camera_dev/regression_gate.py` (must pass with zero regression against `camera_dev/quality_baseline.json`).

Never weaken, loosen, or bypass `camera_dev/regression_gate.py` or `camera_dev/quality_baseline.json`. Update the baseline only when metrics strictly improve.
