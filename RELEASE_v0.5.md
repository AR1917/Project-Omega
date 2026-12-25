# Alpha Unlocked v0.5 — ILCE-7M2 4.01 only
Source candidate, not firmware or APK. Start with this release note; README describes the earlier v0.3 build process, RELEASE_v0.4 describes prior changes.

## Changes and limits
- Display menu Alpha scope: Off, waveform, false color, 1.33x/1.5x/2x desqueeze preview. Waveform uses sampled JPEG luma (64 x 32 bins), not calibrated IRE. False color uses seven JPEG luma zones (0–15 purple, 16–47 blue, 48–95 cyan, 96–143 gray, 144–191 green, 192–234 yellow, 235–255 red). Desqueeze is a fitted preview overlay, not a change to recorded video. False color and desqueeze replace zebra/peaking masks when selected. Scope resets to Off at app startup.
- Sobel peaking replaces simple central differences. Existing thresholds may need tuning on hardware. No native AF changes.
- Focus bracketing stops before another drive request if reported position is already at far endpoint. No assumption that focus position units equal drive steps. No scene-adaptive focus spacing yet.
- Exposure bracket range guard (default on) removes out-of-range compensation offsets in nonmanual modes. Not scene-adaptive HDR. Manual shutter bracket unchanged.
- RAW stacking rejects differing black/white calibration metadata. Existing upstream alignment limitations remain; use tripod and matching exposure for mean. No new RAW alignment or motion rejection.
- Shutter-angle helper tested; menu displays 180-degree reference values. Does not set shutter automatically.
- Subject recognition not implemented. Live view access exists, but no verified eye-to-AF-coordinate interface or model performance budget.
- Open Gate/encoder research: prior symbol index included; no new disassembly or native patches. The supplied a7S research is for another model, and its cropped 3:2 result is not full sensor. Do not port its addresses. Verify any future mode with original video metadata AND matched tripod field-of-view test against 3:2 still; check geometry, dropped frames, heat and recording integrity. No camera write commands supplied.

## Tests
Run `sh test.sh` with JDK17+. Standalone Java tests only; Android UI integration, native libraries and camera behavior not compiled or validated. No APK, no flash image. Do not install until full Android build and review. Follow README for build prerequisites. Use a spare SD card, backup and fully charged battery for eventual supervised hardware tests; these do not guarantee recovery.
