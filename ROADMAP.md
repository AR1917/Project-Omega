# Roadmap

The full roadmap is in `MASTER_REQUIREMENTS.md`. Sprint 24 starts with odd-pixel and subpixel alignment. Sprint 25 covers rotation and scale. Sprint 26 covers persistent sensor calibration. Physical firmware 4.01 validation is pending throughout.

USB tether capture is an offline tested candidate. The recovery journal blocks another run while a shutter or transfer remains unresolved. Native macOS and physical camera validation remain pending. See `docs/OMEGA_USB_CAPTURE_CANDIDATE.md`.

USB continuation: offline session readiness, disconnect recovery before shutter, preview, controls, adaptive burst and verified RAW handoff are in `camera_dev/omega_usb_offline.py`. Native camera capability discovery and physical trials remain pending.
