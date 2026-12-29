#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
echo "==> Python pytest"
python3 -m pytest -q
echo "==> Java host contract tests"
sh test.sh
echo "==> Strict monotonic non-regression gate"
python3 camera_dev/regression_gate.py
echo "==> Requirements traceability CSV integrity"
python3 camera_dev/check_requirements_trace.py
echo "==> JSON manifest schema validation"
python3 camera_dev/validate_manifests.py
echo "ALL PRE-PUSH CHECKS PASSED."
