"""Strict monotonic non-regression gate for Project Omega.

Fails with exit code 1 if ANY tracked benchmark metric or test count regresses
compared to camera_dev/quality_baseline.json. Only equal-or-better results pass.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE_PATH = ROOT / "camera_dev" / "quality_baseline.json"
# Numerical tolerance for cross-platform IEEE-754 floating-point reproducibility only.
FLOAT_EPS = 1e-9


def count_collected_tests():
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    for line in reversed(lines):
        if "test" in line and "collected" in line:
            token = line.split()[0]
            if token.isdigit():
                return int(token)
        if "::" in line:
            return sum(1 for item in lines if "::" in item)
    raise RuntimeError(f"Could not parse pytest collection count from:\n{proc.stdout}")


def evaluate(baseline, current_bench, test_count, *, suite_bench=None):
    failures = []
    min_tests = baseline["min_python_tests"]
    if test_count < min_tests:
        failures.append(f"Python test count regressed: {test_count} < {min_tests}")
    if "min_java_test_files" in baseline:
        java_count = len(list((ROOT / "tests").glob("*Test.java")))
        if java_count < baseline["min_java_test_files"]:
            failures.append(
                f"Java test file count regressed: {java_count} < {baseline['min_java_test_files']}"
            )

    actual = {}
    for c in current_bench["cases"]:
        key = f"{c['scene']}|shift={c['shift_yx'][0]},{c['shift_yx'][1]}|seed={c['seed']}"
        actual[key] = c["results"]["inverse"]

    import math

    def _check_finite(label, value):
        if value is None or isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            failures.append(f"{label} is non-finite: {value!r}")
            return False
        return True

    for key, limits in baseline["cfa_inverse_cases"].items():
        if key not in actual:
            failures.append(f"Missing benchmark case: {key}")
            continue
        inv = actual[key]
        if _check_finite(f"{key} rms_dn", inv.get("rms_dn")) and inv["rms_dn"] > limits["max_rms_dn"] + FLOAT_EPS:
            failures.append(
                f"{key} rms_dn regressed: {inv['rms_dn']:.9f} > {limits['max_rms_dn']:.9f}"
            )
        phase_vals = inv.get("phase_rms_dn") or []
        phase_limits = limits["max_phase_rms_dn"]
        if len(phase_vals) != len(phase_limits):
            failures.append(
                f"{key} phase_rms_dn length mismatch: {len(phase_vals)} != {len(phase_limits)}"
            )
        else:
            for idx, (val, limit) in enumerate(zip(phase_vals, phase_limits)):
                if _check_finite(f"{key} phase_rms_dn[{idx}]", val) and val > limit + FLOAT_EPS:
                    failures.append(
                        f"{key} phase_rms_dn[{idx}] regressed: {val:.9f} > {limit:.9f}"
                    )
        if "min_mtf50" in limits:
            mtf = inv.get("mtf50")
            if _check_finite(f"{key} mtf50", mtf) and mtf < limits["min_mtf50"] - FLOAT_EPS:
                failures.append(
                    f"{key} mtf50 regressed: {mtf} < {limits['min_mtf50']:.9f}"
                )
        if "max_false_chroma_rms_dn" in limits:
            fc = inv.get("false_chroma_rms_dn_rounded")
            if _check_finite(f"{key} false_chroma_rms_dn", fc) and fc > limits["max_false_chroma_rms_dn"] + FLOAT_EPS:
                failures.append(
                    f"{key} false_chroma_rms_dn regressed: {fc:.9f} > {limits['max_false_chroma_rms_dn']:.9f}"
                )

    if "benchmark_cfa_suite_cases" in baseline and suite_bench is not None:
        for scene_name, limits in baseline["benchmark_cfa_suite_cases"].items():
            if scene_name not in suite_bench:
                failures.append(f"Missing suite benchmark scene: {scene_name}")
                continue
            vals = suite_bench[scene_name]
            if _check_finite(f"suite:{scene_name} inverse_rms_dn", vals.get("inverse_rms_dn")) and vals["inverse_rms_dn"] > limits["max_inverse_rms_dn"] + FLOAT_EPS:
                failures.append(
                    f"suite:{scene_name} inverse_rms_dn regressed: "
                    f"{vals['inverse_rms_dn']:.9f} > {limits['max_inverse_rms_dn']:.9f}"
                )
            if _check_finite(f"suite:{scene_name} burst_rms_dn", vals.get("burst_rms_dn")) and vals["burst_rms_dn"] > limits["max_burst_rms_dn"] + FLOAT_EPS:
                failures.append(
                    f"suite:{scene_name} burst_rms_dn regressed: "
                    f"{vals['burst_rms_dn']:.9f} > {limits['max_burst_rms_dn']:.9f}"
                )
    return failures


def main():
    import time

    start = time.perf_counter()
    baseline = json.loads(BASELINE_PATH.read_text())
    sys.path.insert(0, str(ROOT / "computational"))
    import benchmark_cfa_inverse
    import benchmark_cfa_suite

    current_bench = benchmark_cfa_inverse.run()
    suite_bench = benchmark_cfa_suite.run() if "benchmark_cfa_suite_cases" in baseline else None
    test_count = count_collected_tests()
    elapsed = time.perf_counter() - start
    import resource
    rss_raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports ru_maxrss in KiB; macOS reports bytes.
    rss_mb = rss_raw / (1024.0 * 1024.0) if sys.platform == "darwin" else rss_raw / 1024.0
    failures = evaluate(baseline, current_bench, test_count, suite_bench=suite_bench)
    max_seconds = baseline.get("max_gate_seconds")
    if max_seconds is not None and elapsed > float(max_seconds):
        failures.append(f"Gate runtime regressed: {elapsed:.2f}s > {float(max_seconds):.2f}s")
    max_rss = baseline.get("max_rss_mb")
    if max_rss is not None and rss_mb > float(max_rss):
        failures.append(f"Gate peak RSS regressed: {rss_mb:.1f} MB > {float(max_rss):.1f} MB")
    if failures:
        print("NON-REGRESSION GATE FAILED:", file=sys.stderr)
        for msg in failures:
            print(f"  - {msg}", file=sys.stderr)
        return 1
    suite_count = len(baseline.get("benchmark_cfa_suite_cases", {}))
    print(
        f"NON-REGRESSION GATE PASSED ({elapsed:.2f}s, {rss_mb:.1f} MB RSS): "
        f"{len(baseline['cfa_inverse_cases'])} inverse cases, "
        f"{suite_count} suite scenes, and {test_count} Python tests meet or exceed baseline."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
