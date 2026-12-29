"""Synchronize PROJECT_STATE.json with the current git HEAD and test floors (#86)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def current_head_sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def update_state(root=ROOT):
    state_path = root / "PROJECT_STATE.json"
    baseline_path = root / "camera_dev" / "quality_baseline.json"
    state = json.loads(state_path.read_text())
    baseline = json.loads(baseline_path.read_text())
    state["latest_host_verified_commit"] = current_head_sha()
    state["min_python_tests"] = baseline["min_python_tests"]
    state["min_java_test_files"] = baseline["min_java_test_files"]
    state_path.write_text(json.dumps(state, indent=2) + "\n")
    return state


def main():
    updated = update_state()
    print(json.dumps(updated, indent=2))


if __name__ == "__main__":
    main()
