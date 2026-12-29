# Contributing to Project Omega (`ALPHA UNLOCKED`)

All human contributors and AI agents must follow [AGENTS.md](AGENTS.md) and the
strict monotonic non-regression policy.

## Required Checks Before Every Push

```bash
sh camera_dev/pre_push_check.sh
```

This runs:
1. `python3 -m pytest -q` (must pass and stay `>= min_python_tests`)
2. `sh test.sh` (all Java 8 target host contract tests, zero failures)
3. `python3 camera_dev/regression_gate.py` (zero metric regressions across tracked benchmarks)
4. `python3 camera_dev/check_requirements_trace.py` (CSV validity & unique IDs)
5. `python3 camera_dev/validate_manifests.py` (JSON manifest schema checks)

Optional local git hook:

```bash
sh camera_dev/install_git_hooks.sh
```

## Non-Negotiable Rules
- Never modify or delete original `.ARW` files.
- Never weaken `camera_dev/quality_baseline.json` or `camera_dev/regression_gate.py`.
- Never claim host-tested code is physically verified on an `ILCE-7M2` (firmware `4.01`).
- Follow [docs/API_STABILITY_GUIDE.md](docs/API_STABILITY_GUIDE.md) for additive backward-compatible APIs.
