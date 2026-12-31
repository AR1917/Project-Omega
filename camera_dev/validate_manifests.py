"""Validate key JSON manifests and baselines against required schema fields (#87)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def validate_all(root=ROOT):
    errors = []
    baseline_path = root / "camera_dev" / "quality_baseline.json"
    if baseline_path.exists():
        b = json.loads(baseline_path.read_text())
        for req in ("policy", "min_python_tests", "min_java_test_files", "cfa_inverse_cases"):
            if req not in b:
                errors.append(f"quality_baseline.json missing required key: {req}")
    else:
        errors.append("Missing camera_dev/quality_baseline.json")

    state_path = root / "PROJECT_STATE.json"
    if state_path.exists():
        s = json.loads(state_path.read_text())
        for req in ("current_sprint", "target", "requirements_count"):
            if req not in s:
                errors.append(f"PROJECT_STATE.json missing required key: {req}")
    else:
        errors.append("Missing PROJECT_STATE.json")

    manifest_path = root / "RAW_FIXTURE_MANIFEST.json"
    if manifest_path.exists():
        json.loads(manifest_path.read_text())

    cap_path = root / "CAPABILITY_REGISTRY.json"
    if cap_path.exists():
        c = json.loads(cap_path.read_text())
        for req in ("target", "observed_on_physical_camera"):
            if req not in c:
                errors.append(f"CAPABILITY_REGISTRY.json missing required key: {req}")

    bench_base = root / "BENCHMARK_BASELINE.json"
    if bench_base.exists():
        json.loads(bench_base.read_text())

    hist_path = root / "BENCHMARK_HISTORY.json"
    if hist_path.exists():
        h = json.loads(hist_path.read_text())
        if not isinstance(h.get("records"), list):
            errors.append("BENCHMARK_HISTORY.json missing 'records' list")

    fm_path = root / "FEATURE_MATRIX.json"
    if fm_path.exists():
        fm = json.loads(fm_path.read_text())
        if not isinstance(fm, dict) or not fm:
            errors.append("FEATURE_MATRIX.json must be a non-empty JSON object")

    pmca_path = root / "pmca-source.yaml"
    if not pmca_path.exists():
        errors.append("Missing pmca-source.yaml")

    return errors


def main():
    errors = validate_all()
    if errors:
        print("MANIFEST VALIDATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("MANIFEST VALIDATION PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
