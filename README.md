# Project Omega (`ALPHA UNLOCKED` — Sony ILCE-7M2)

Conservative still-photography camera application and desktop computational RAW
reconstruction suite targeting the **Sony ILCE-7M2 (firmware 4.01)**.

> **Hardware Validation Status:** All recent software changes are **host-verified**
> (Python `pytest`, Java 8 contract tests, and strict non-regression benchmarks).
> Full Android APK builds and physical ILCE-7M2 firmware 4.01 testing remain **pending**.

## Architecture

```mermaid
flowchart LR
    Cam["OM-Kamera-A7II\n(Camera App, Android 4.x)"] -->|"/api/media, /api/thumb\n/api/file (Range 206), /api/sha256"| Pull["camera_pull.py\n(Selective Wi-Fi Pull)"]
    Pull --> Align["handheld_overlay.py\nreal_pair_overlay.py\ncfa_registration.py"]
    Align --> Recon["cfa_inverse.py\ncfa_multiscale.py\nraw_advanced.py"]
    Recon --> Out["omega_pipeline.py\n(16-bit TIFF + provenance.json)"]
    Gate["regression_gate.py\nquality_baseline.json"] -. "Strict non-regression" .-> Recon
```

## Quickstart

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r computational/requirements.txt pytest

# Run all quality, test, and traceability gates
sh camera_dev/pre_push_check.sh
```

Or install the local `pre-push` hook:

```bash
sh camera_dev/install_git_hooks.sh
```

## Strict Non-Regression Policy

Every change by any contributor or AI agent must satisfy [AGENTS.md](AGENTS.md):
1. `python -m pytest -q` (count `>= min_python_tests` in `camera_dev/quality_baseline.json`)
2. `sh test.sh` (zero failures, count `>= min_java_test_files`)
3. `python camera_dev/regression_gate.py` (zero metric regressions across tracked benchmarks)
4. `python camera_dev/check_requirements_trace.py` (valid CSV, unique requirement IDs)

Original `.ARW` files are preserved byte for byte at all times.
