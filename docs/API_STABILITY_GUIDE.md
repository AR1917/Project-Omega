# API Stability & Non-Breaking Contract Guide (#98)

All contributors and AI agents must preserve backward compatibility across:
1. **Camera HTTP API (`/api/*`):** Keep existing routes, query parameter names, and `"schema": 1` JSON error payloads intact. Add new fields additively rather than renaming or removing existing keys.
2. **Python Desktop CLIs (`computational/`):** Existing positional arguments and default keyword arguments must continue working identically. New options must be opt-in keyword arguments with conservative defaults.
3. **Java Host Contracts (`Alpha*.java`):** Preserve public method signatures used by `tests/*Test.java` and `RawTools.java`. Always run `sh camera_dev/pre_push_check.sh` before pushing.
4. **Strict Non-Regression:** Never weaken `camera_dev/quality_baseline.json` or `camera_dev/regression_gate.py`.
