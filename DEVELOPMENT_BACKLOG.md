# ALPHA UNLOCKED development backlog

Numbering follows the 50-item Sprint 14 improvement list. **Host** identifies work included in Sprint 15. **Camera** identifies work that requires firmware 4.01 captures or device access to validate. Unmarked entries remain open.

| ID | Improvement | State |
|---|---|---|
| 1 | Offset sampling grid | Host |
| 2 | Agreement-based sharp reference | Host, up to 24 frames |
| 3 | CFA-safe translation alignment | Host, four sensor pixels per axis in bursts up to 24 |
| 4 | Region-local rejection | Host, Bayer-preserving region comparisons for bursts up to 24 |
| 5 | Rejection threshold calibration | Camera |
| 6 | Noise-resistant sharpness ranking | |
| 7 | Rotation and scale detection | Host, conservative screening for small shifts; resampling open |
| 8 | Exposure matching before averaging | |
| 9 | Defective-pixel weighting | |
| 10 | Estimate merge benefit | |
| 11 | Visible fallback and retained count | Host |
| 12 | Rejection diagnostics | Host, accepted shifts, detail and region disagreements; widespread brightness change reported separately |
| 13 | AF hit rate from captured RAWs | Camera |
| 14 | AF repeatability and accuracy | Camera |
| 15 | Selectable sharpness region | |
| 16 | Manual focus direction | |
| 17 | Reset focus guidance on reframing | |
| 18 | Recover a briefly occluded track | |
| 19 | Reduce track swaps | |
| 20 | Manual face selection | |
| 21 | Eye selection stability | |
| 22 | Calibrated eye-to-image mapping | Camera |
| 23 | Selectable motion region | |
| 24 | Deliberate panning classification | |
| 25 | Coarse-to-fine motion search | |
| 26 | Preview latency and cadence | Camera |
| 27 | Compare shutter advice to captured blur | Camera |
| 28 | Measure stabilization configurations | Camera |
| 29 | Show faster-shutter exposure cost | |
| 30 | RAW highlight headroom | Camera |
| 31 | Adaptive exposure bracket spacing | |
| 32 | Separate flicker from movement | |
| 33 | Adaptive focus bracket spacing | |
| 34 | Pre-merge depth coverage checks | |
| 35 | Focus breathing alignment | |
| 36 | Depth-boundary halo reduction | |
| 37 | Moving-region rejection in focus stacks | |
| 38 | Bayer and black-level verification | Camera |
| 39 | Directional demosaic evaluation | |
| 40 | Independent chroma denoising | |
| 41 | Highlight reconstruction | |
| 42 | Measured lens correction | Camera |
| 43 | Post-burst review | |
| 44 | Burst disagreement preview | Host, primary sampled-region map; firmware display check pending |
| 45 | Processing progress and cancellation stages | |
| 46 | Interrupted export recovery | Host, staged publish and identifiable pending files; power-loss trials open |
| 47 | Device memory, heat, and write benchmarks | Camera |
| 48 | Firmware 4.01 fixture set | Camera |
| 49 | Blind RAW versus merge evaluation | Camera |
| 50 | Release-bound physical evidence | Camera, existing candidate hash gates provide a starting point |

Sprint 21 adds graduated same-phase feathering to item 4 and records feathered pixel coverage for item 12. Camera validation is still pending.

Sprint 22 adds host implementations for items 6, 8 and 10, plus transient outlier screening for item 9. Persistent defect calibration and mixed exposure and noise regressions remain open.

[Sprint 23 scope and acceptance evidence](SPRINT23_PLAN.md)
