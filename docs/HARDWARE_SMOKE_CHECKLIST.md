# Physical Hardware Smoke-Test Checklist — Sony ILCE-7M2 (Firmware 4.01) (#99)

Run this checklist **only when physically testing** a signed/built APK on camera hardware.
Do not mark any item passed based on host simulation alone.

- [ ] App launches cleanly from `MENU -> Application -> Application List`.
- [ ] Physical control wheel & dials scroll crisply with no lingering backlog overshoot (`AlphaWheelGuard`).
- [ ] Menu exit returns to Sony stock shooting mode intact with no changed firmware protections.
- [ ] `/api/media`, `/api/thumb`, `/api/telemetry`, `/api/logs`, and `/api/sha256` respond cleanly with valid code `k`.
- [ ] `camera_pull.py` downloads 1 ARW, resumes cleanly after Wi-Fi disconnect (`206 Partial Content`), and matches SHA-256.
- [ ] Original `DCIM/*.ARW` files remain byte-for-byte identical after all tests.
- [ ] Battery voltage (mV) and thermal readings logged per `docs/FIELD_PROFILING_PROTOCOL.md`.
