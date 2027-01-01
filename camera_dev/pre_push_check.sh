#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -n "${VIRTUAL_ENV:-}" ] && [ -x "${VIRTUAL_ENV}/bin/python" ]; then
    PYTHON="${VIRTUAL_ENV}/bin/python"
elif [ -x ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
else
    PYTHON="python3"
fi
echo "==> Python pytest ($PYTHON)"
"$PYTHON" -m pytest -q
echo "==> Java host contract tests"
sh test.sh
echo "==> Persistent journal regression"
sh camera_dev/round5_tests/run.sh
echo "==> Strict monotonic non-regression gate"
"$PYTHON" camera_dev/regression_gate.py
echo "==> Requirements traceability CSV integrity"
"$PYTHON" camera_dev/check_requirements_trace.py
echo "==> JSON manifest schema validation"
"$PYTHON" camera_dev/validate_manifests.py
echo "ALL PRE-PUSH CHECKS PASSED."
