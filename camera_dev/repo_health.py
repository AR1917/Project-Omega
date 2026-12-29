"""Print a concise repository health snapshot in one command (#100)."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _verify_raw_fixtures(root):
    manifest_path = root / "RAW_FIXTURE_MANIFEST.json"
    if not manifest_path.exists():
        return {"manifest_present": False, "verified": 0, "missing": 0, "mismatched": 0}
    manifest = json.loads(manifest_path.read_text())
    entries = manifest.get("entries", [])
    verified = missing = mismatched = 0
    for entry in entries:
        candidate = root / "raw" / entry["name"]
        if not candidate.exists():
            missing += 1
            continue
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if digest == entry.get("sha256"):
            verified += 1
        else:
            mismatched += 1
    return {
        "manifest_present": True,
        "total": len(entries),
        "verified": verified,
        "missing": missing,
        "mismatched": mismatched,
    }


def _git_value(root, args, default="unknown"):
    """Return Git metadata when available; tolerate tarball snapshots without .git."""
    try:
        value = subprocess.check_output(
            ["git", *args], cwd=root, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return default
    return value or default


def snapshot(root=ROOT):
    baseline = json.loads((root / "camera_dev" / "quality_baseline.json").read_text())
    cap = json.loads((root / "CAPABILITY_REGISTRY.json").read_text())
    head = _git_value(root, ["rev-parse", "--short", "HEAD"])
    branch = _git_value(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    java_tests = len(list((root / "tests").glob("*Test.java")))
    evidence_dir = root / "camera_dev" / "evidence"
    evidence_files = len(list(evidence_dir.glob("*"))) if evidence_dir.exists() else 0
    history_path = root / "BENCHMARK_HISTORY.json"
    history_records = len(json.loads(history_path.read_text()).get("records", [])) if history_path.exists() else 0
    return {
        "branch": branch,
        "head": head,
        "policy": baseline.get("policy"),
        "min_python_tests": baseline.get("min_python_tests"),
        "min_java_test_files": baseline.get("min_java_test_files"),
        "actual_java_test_files": java_tests,
        "max_gate_seconds": baseline.get("max_gate_seconds"),
        "max_rss_mb": baseline.get("max_rss_mb"),
        "inverse_baseline_cases": len(baseline.get("cfa_inverse_cases", {})),
        "suite_baseline_scenes": len(baseline.get("benchmark_cfa_suite_cases", {})),
        "raw_fixture_verification": _verify_raw_fixtures(root),
        "evidence_files": evidence_files,
        "benchmark_history_records": history_records,
        "observed_on_physical_camera": cap.get("observed_on_physical_camera", False),
        "feature_flags": cap.get("feature_flags", {}),
    }


def main():
    print(json.dumps(snapshot(), indent=2))


if __name__ == "__main__":
    main()
