# Matched Burst Capture Protocol (Sony ILCE-7M2, Firmware 4.01)

Use this checklist when capturing real RAW burst fixtures for Project Omega
quality benchmarks. Pairs with differing aperture, shutter, ISO, or framing
(such as `DSC00626/27`) are **alignment fixtures only** and must not be used
to claim multi-frame reconstruction quality gains.

## Camera settings
- **Mode:** Manual (`M`)
- **Format:** RAW (uncompressed 14-bit preferred when supported)
- **Aperture:** Locked (e.g., `f/5.6` for peak sharpness)
- **Shutter speed:** Locked (fast enough to eliminate motion blur; e.g., `1/250 s`)
- **ISO:** Locked (capture separate series at ISO 100, ISO 1600, and ISO 6400)
- **White balance:** Locked Kelvin (not Auto WB)
- **Focus:** Manual focus (or AF-S locked once before the burst)
- **Drive:** Continuous burst, 5–8 frames per set

## Scene requirements
1. Static high-contrast slanted edge + fine texture + neutral gray patch.
2. Separate dark-frame / cap-on burst (same ISO & shutter) for read-noise calibration.
3. Optional controlled motion frame (flag explicitly in fixture manifest).

## Integrity rules
- Never modify original `.ARW` files.
- Record SHA-256 hashes in `RAW_FIXTURE_MANIFEST.json` before analysis.
- Label pairs failing exposure/aperture match checks as `alignment_only_not_for_fusion`.
