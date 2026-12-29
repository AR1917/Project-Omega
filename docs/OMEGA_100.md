# Sprint 24 backlog by original item number

Status as of the first implementation pass. Evidence paths are relative to camera_dev/evidence unless specified. Partial groups still require follow-up.

| IDs | Status | Evidence or dependency |
|---|---|---|
|1,10,100|Blocked|Matched captures per docs/MATCHED_BURST_PROTOCOL.md|
|2,4,7,9|Host implemented|verified-import.json and computational/verified_arw.py|
|3,5,6,8|Partial|Source hash and extraction recorded. Add independent replay, odd crop support and channel headroom.|
|11,20|Open|Measured PSF and sealed test corpus|
|12,13,17,19|Synthetic measurements|quality-audit.json and computational/test_quality_audit.py|
|14–16,18|Partial|Color frequency bands, neutral false chroma, alternating error and overshoot proxies need optical targets.|
|21–30|Experimental|cfa_inverse.py and existing benchmarks. Need integrated forward/adjoint, calibrated uncertainty, comparison and tiling.|
|31,32|Measured|pair-626-627.json. Preview models with spatial holdouts and full-size tile residuals.|
|33–40|Partial|Assess corner support, repeated patterns, lens profiles, occlusion and local warp accuracy.|
|41–50|Partial|Pair confidence and motion fixture. Need independent exposure, motion, focus and bracket sequences.|
|51–60|Pending calibration|Repeated dark, flat and lens chart sequences required.|
|61,62,66–70|Partial|Pipeline and overlays exist. Need resumable jobs, interactive review and calibrated RGB export.|
|63–65|Host implemented|omega_pipeline.py staged directory, disk check and provenance|
|71|Open|Require Android build after reproducibility check|
|72–80|Pending hardware|Physical access and explicit experiment approval required.|
|81,84,85|Partial|TIFF bounds and numeric checks. Need strict schema and full memory budget.|
|82,83,86,87|Host implemented|Rehash, fresh destination, retry and concurrent publication tests|
|88–90|Open|Review media authorization, push checks and dependency locks|
|91,93–96|Updated|Project state, benchmark history and audit evidence|
|92,97–99|Partial|Refresh matrix links, platform baselines, release packaging and handoff.|
