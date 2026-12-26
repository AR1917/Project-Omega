# Sprint 24 progress

The first odd-pixel RAW fixture shifts scene content by one sensor pixel while preserving each frame's own Bayer mosaic. The current RAW Mean path retains a single reference frame, which avoids mixing CFA channels. A trial that treated the odd displacement as a direct pixel shift failed its CFA output check and was removed. Full odd-pixel and subpixel reconstruction remain open.

The Project Omega master specification is linked to 1,547 trace entries across 73 sections. Evidence pointers are contextual and statuses are conservative. Requirements that need physical observations remain open. The two supplied firmware 4.01 compressed ARWs have full Java-to-LibRaw decoder parity. The specified DSC00627.ARW and an uncompressed 4.01 capture remain unavailable.

Host verification before the line-ending correction passed 48 Java suites, 184 Python tests, and two clean matching unsigned APK builds. The APK hash is unchanged from Sprint 23 because no packaged application source changed. The odd-pixel test verifies a safe fallback, not odd-pixel fusion.

## Desktop CFA translation prototype

The earlier direct shift used a candidate address at (y + dy, x + dx) in the source mosaic. With odd offsets that address has a different Bayer phase from the destination. The green registration score alone could not validate red or blue samples. The prototype instead maps each reference phase onto the same sensor phase in the source and interpolates within that phase's half-resolution grid. Coordinates are reference-to-source in (y, x) order. Crop origins specify sensor coordinates of each stored array's upper-left pixel.

The offline API accepts equal-exposure mosaics with matching calibration and a supplied translation. It returns the fused mosaic and a contribution mask. Clipped samples, incomplete interpolation support, large neighborhood variation and large temporal residuals retain the original reference. Noise is a caller-supplied threshold in RAW codes. These are heuristic rejection gates. Automatic shift estimation, joint reconstruction, a linear RGB comparison, measured MTF and camera integration remain open. The camera app keeps its existing fallback.

## Capture protocol

Use fixed focus, aperture, ISO, shutter, white balance and RAW format. Include a chart with slanted edges, fine monochrome texture and saturated color boundaries. Take a tripod control burst, then a set with small translations on a calibrated stage. Measure actual sensor-plane shift from the chart. Record rotation and zoom changes in separate sequences, then capture foreground and background targets from displaced viewpoints to test parallax. Include a handheld repetition and a separate moving-subject burst. Retain originals and record file hashes, firmware, lens, focal length, exposure and capture order. DSC00627 is still missing. The independent DSC00628 and DSC00634 decoder evidence remains in camera_dev/evidence/omega-decoder-parity.json.
