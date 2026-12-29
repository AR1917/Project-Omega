"""Print a concise repository health snapshot in one command (#100)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def snapshot(root=ROOT):
    baseline = json.loads((root / "camera_dev" / "quality_baseline.json").read_text())
    cap = json.loads((root / "CAPABILITY_REGISTRY.json").read_text())
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True).strip()
    branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, text=True).strip()
    java_tests = len(list((root / "tests").glob("*Test.java")))
    return {
        "branch": branch,
        "head": head,
        "policy": baseline.get("policy"),
        "min_python_tests": baseline.get("min_python_tests"),
        "min_java_test_files": baseline.get("min_java_test_files"),
        "actual_java_test_files": java_tests,
        "inverse_baseline_cases": len(baseline.get("cfa_inverse_cases", {})),
        "suite_baseline_scenes": len(baseline.get("benchmark_cfa_suite_cases", {})),
        "observed_on_physical_camera": cap.get("observed_on_physical_camera", False),
        "feature_flags": cap.get("feature_flags", {}),
    }


def main():
    print(json.dumps(snapshot(), indent=2))


if __name__ == "__main__":
    main()
