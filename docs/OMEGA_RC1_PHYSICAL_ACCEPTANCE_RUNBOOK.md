# OMEGA_A7II_RC1 Physical Acceptance Runbook

> **DO NOT EXECUTE AUTONOMOUSLY.** Requires explicit owner authorization, charged battery, dedicated test SD card with original `.ARW` backups, and previously successful PMCA app-mode installer.

1. **Pre-Install**: Record stock camera settings, verify `OMEGA_A7II_RC1.apk` SHA-256 and v1 signing certificate, and keep a copy of known-good Preview V2 APK.
2. **Phase 1 — Launch & Preview (No Shutter)**: Launch app, confirm zero spontaneous shutter, 2 min then 10 min smooth live preview, 5 launch/exit cycles via `MENU`/`BACK`, and no auto-launch on power cycle.
3. **Phase 2 — Controls (No Shutter)**: Test M-mode front/rear dials, ISO/EC/mode readback, AF/MF, half-press/release, `Fn`, `DISP`, and custom keys. Abort and revert if readback disagrees.
4. **Phase 3 — Authorized Single & Bounded Burst Capture**: Capture 1 single RAW, verify 1 shutter and 1 valid `.ARW` with matching checksum; then 1× 2-frame and 1× 5-frame max burst.
5. **Phase 4 — Offline Processing & Export**: Process authorized matched RAWs, verify full dimensions, histogram, confidence/fallback, and original `.ARW` byte-for-byte preservation.
6. **Phase 5 — Cancel & Stock Return**: Cancel processing cleanly, exit to stock Sony UI, and verify normal camera operation.
