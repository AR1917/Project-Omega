# Sprint 24 progress

The first odd-pixel RAW fixture shifts scene content by one sensor pixel while preserving each frame's own Bayer mosaic. The current RAW Mean path retains a single reference frame, which avoids mixing CFA channels. A trial that treated the odd displacement as a direct pixel shift failed its CFA output check and was removed. Full odd-pixel and subpixel reconstruction remain open.

The Project Omega master specification is linked to 1,547 trace entries across 73 sections. Evidence pointers are contextual and statuses are conservative. Requirements that need physical observations remain open. The two supplied firmware 4.01 compressed ARWs have full Java-to-LibRaw decoder parity. The specified DSC00627.ARW and an uncompressed 4.01 capture remain unavailable.

Host verification before the line-ending correction passed 48 Java suites, 184 Python tests, and two clean matching unsigned APK builds. The APK hash is unchanged from Sprint 23 because no packaged application source changed. The odd-pixel test verifies a safe fallback, not odd-pixel fusion.
