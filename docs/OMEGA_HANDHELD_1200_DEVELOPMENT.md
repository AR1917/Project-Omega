# PROJECT OMEGA — HANDHELD IMAGING DEVELOPMENT SPECIFICATION
## 1,200 actionable engineering improvements for the Sony α7 II (ILCE-7M2, firmware 4.01)

**Research and design baseline:** 29 December 2026 | **Repository:** [AR1917/Project-Omega](https://github.com/AR1917/Project-Omega) | **Inspected main revision:** `1dfed94843556ed784c9584a55ad26f37e17e2a5`  
**Proposed repository location:** `docs/OMEGA_HANDHELD_1200_DEVELOPMENT.md`  
**Status:** Proposed engineering specification. No implementation, new benchmark execution, APK installation or demonstrated quality improvement is implied. For use by the repository's contributor/coding agents.

## 1. Executive decision

Build a **handheld-first, reference-preserving, confidence-gated computational imaging engine**, not a tripod-dependent pixel-shift clone or a generic sharpening filter. The photographer may translate, rotate, tilt, walk, change distance, or shoot from a different position. Adjacent frames need not share exact framing. Natural micro-motion can provide otherwise unsampled spatial information; macro-motion, parallax, blur, changing light and moving objects can instead destroy correspondence. The engine must distinguish the two.

The system should work with ordinary single-shot photography when additional data are unhelpful. One button may request a computational capture session, but the camera must never force a long burst, block normal photography, discard originals, or publish a superficially sharp result that has less truthful detail.

**The first major milestone** is robust matched handheld capture and verified local correspondence, followed by calibrated CFA fusion, adaptive RAW noise reduction and a measured 48 MP-class reconstruction candidate. A 96 MP grid is a subsequent ambitious milestone, not an unconditional result. Build non-destructive image layers over the same shared geometry and provenance system; do not create separate inconsistent alignment implementations for HDR, focus stacks, stitching and layers.

### What “2×” means (required for honest comparisons)

| Claim | Operational definition | Qualification |
|---|---|---|
| 2× pixel count | 48 million output pixels vs 24 million | About √2 = 1.414× linear pixel dimensions. Not proof of added scene detail. Example 8484×5656. |
| 2× linear sampling density | 12000×8000 output vs 6000×4000 | 4× pixel count = 96 MP. Requires independently shifted observations and adequate optics; output size alone does not prove 2× resolving power. |
| 2× genuine resolution | Twice the maximum reliably separable spatial frequency at the same field of view, with truth/alias controls | Must use independently characterized resolution charts and consistent units, not compare cycles/output pixel at different resizing. May be physically unattainable for many scenes. |
| 2× sharpness | 2× MTF50 measured in cycles per original sensor pixel or line pairs per image height on matched conditions | Must corroborate with MTF10, actual chart detail, overshoot, ringing and texture. No claiming success solely from sharpening. |
| 2× SNR | Signal/noise ratio doubled (noise RMS halved at the same signal and gain) | Four identical-signal independent equal-variance frames can theoretically achieve this; motion, correlated noise, blur and unequal weights decrease gain. |
| +1 EV usable dynamic range | Twice the usable radiance ratio at a defined noise/clipping criterion | Must show retained shadows/highlights on a measured step wedge and keep motion artifacts under control. |
| 2× focus coverage | Twice the accepted in-focus depth interval at agreed MTF/blur criterion | Focus stacking can improve depth coverage, not necessarily native spatial resolution. |
| Panorama capacity | More genuine covered scene pixels at fixed angular scale | Expanded scene coverage is not 2× sharpness of the original view. |

A demand for every sequential work item to independently double both MTF50 and resolution would imply exponential 2^1000 growth in each metric. The finite optical transfer function, sensor sampling, photons, scene motion and acquisition budget preclude this. This specification therefore defines **1,000 distinct implementation/qualification work packages in 100 major engineering modules**, not 1,000 claimed standalone breakthroughs. Each has a concrete engineering action, predecessor comparison and module-level gate. Target 2× in the relevant photographic metric where feasible; for infrastructure and safety, target zero regressions and measurable enablement. Some actions are research gates, not guaranteed deployable features.

### Design invariants (non-negotiable)

- Retain original ARWs byte-for-byte, their immutable SHA-256 hashes and an unenhanced reference. Never rewrite camera firmware, bootloaders, lens/IBIS actuator registers or factory protections.
- No generative sharpening, fabricated text, synthesized textures, enhancement that invents scene content, or unsupported enlargement presented as actual resolved detail.
- Do not install an experimental APK, change camera hardware behavior, or remove photographs without explicit authorization. Read-only probes first.
- Camera independently usable, no cloud or network requirement. Reference implementation in existing local Python modules is a scientific validation bench; on-camera Java/native port follows qualified resource limits. If a mode cannot fit, label it offline-only and keep it optional; do not silently require a computer.
- Preserve reference perspective and framing by default. Partial auxiliary coverage is valid. Holes, occlusion, uncertainty and dynamic regions must be masked; never fill with an invented scene.
- Respect `AGENTS.md` and `camera_dev/quality_baseline.json`. Failure of ANY existing tracked metric means reject/redesign or leave candidate disabled. Never weaken thresholds, remove coverage, or count a host contract as real-camera support.
- A small measurable gain with no other loss is accepted; an unmeasured “2× improvement” is not. No performance or feature convenience can waive the quality gate.

## 2. Repository audit: baseline, not speculation

Repository tree inspected: 687 entries including directories. Targeted documentation, numerical evidence, and function/class source were examined; other paths below are proposed integration points identified in the tree, not claimed as fully audited implementations.

| Evidence observed in the inspected revision | Consequence |
|---|---|
| `HANDOFF.md`, `PROJECT_STATE.json` track 1,547 existing requirements; older checkpoint fields describe 259+ Python / 59 Java host test files. The actual gate configuration at inspection demands at least 260 Python tests and 60 Java test files, max gate time 120 s and max RSS 1024 MB. | Records differ across checkpoints; use the checked-out gate as authoritative minimum, and independently run current tests. Do not overwrite state or loosen minima. |
| `AlphaRawStackQuality.java` has sparse same-CFA fixed-exposure screening, grid=5, 6×6 tile samples, even-shift search windows and limited local screening. | Keep fast safe path. Add full-resolution shared alignment on validated tiles, not a claim that existing sparse checks solve handheld parallax. |
| `AlphaStackCapture.java` permits 4/8/16/32 and guards manual exposure/focus, single drive and timer; `AlphaRawPipeline.java` is an experimental NR/HDR adapter with 2–8 input frames and explicit verified-backend gate. | A 16/32 candidate capture profile is not proof that native processing supports 16/32. Reconcile capture and backend contracts only after explicit capability tests. |
| `cfa_registration.py`: translation, pyramid, similarity and local shift field functions exist. `geometry_advanced.py` offers dense flow fallback and piecewise affine mesh warp. | Reuse these in a unified, typed transform/confidence result shared by all modes. Local diagnostics are not automatically production-ready warp fields. |
| `cfa_inverse.py` implements a host four-CFA-lattice inverse experiment with area footprint, optional PSF, robust weights and tiling. `cfa_multiscale.py` has equal-exposure phase-safe low-band fusion. | Improve physical model, local warp and calibrated support first. A native-lattice reconstruction is not yet a qualified 96 MP RGB super-resolution solver. |
| `docs/SPRINT30_OFFLINE_UPGRADES.md` describes 66 synthetic cases with six RMS regressions; experimental footprint improves two noiseless frequencies but regresses at the highest (11.8403 → 12.0886 DN). | Reject default enablement. Fix actual model and independent holdouts; do not cherry-pick two wins. |
| `focus_stack.py` accepts aligned linear RGB and optional confidence/smoothed labels; `omega_pano.py` supports pairwise stitching and projections. | Extend and integrate existing functions; use validated source warps, multi-row graph, focus breathing, masks. |
| `AlphaRecipeStore.java` supports only bounded YAML look keys (name, style, saturation, contrast, sharpness, white_balance, exposure_ev). | Extend via a versioned image-layer project graph; preserve backwards reading of original recipes. Do not misrepresent the existing recipe as a raster layer engine. |
| Two compressed firmware 4.01 RAW files reported to match LibRaw across 6024×4024 decoded samples; four uploaded fixtures overall. | Excellent decoder evidence, not enough for real-image resolution claim. Obtain matched repeated captures, uncompressed fixture and physical-device tests. |
| Sprint 23 dark-burst synthetic replay: in its drift/noise case common-scale RMSE 13.9754 → 6.2966 DN vs sprint21 (2.22× error reduction); historical handoff also reports 17.65 → 6.30 DN under another recorded baseline. | Treat each comparison as dataset- and predecessor-specific. A synthetic noise improvement is not 2× resolving power. |
| Sprint 24 reports controlled translation errors 0.004–0.063 px; low-band mean RMS 6.010 → 5.979 DN over five held-out seeds. | Promising controlled evidence; not a measured physical camera improvement. |
| DSC00626/27 real-pair similarity transform originally gives 83.86% overlap; later radiometry report gives 83.70%, median local residual 19.87 px, p95 75.60 px, median sharpness ratio 0.472, and zero reliable overlap at its existing gate. Exposure/aperture/framing differ. | Central lesson: visually overlapping handheld frames can be geometrically and photometrically unsuitable for fusion. This pair is **alignment-only**, never evidence of quality gain from combining them. |
| `research/NATIVE_RAW_AF.md` identifies native filter stub declarations but no proven ownership/API behavior; historical DEV28 release leaves live camera wiring, RAW tests and APK builds unverified. | No calling unknown native filters, no factory changes. Physical camera compatibility still pending. |

Primary repository evidence (revision pinned):
- [AGENTS.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/AGENTS.md)
- [HANDOFF.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/HANDOFF.md)
- [NEXT_TASK.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/NEXT_TASK.md)
- [KNOWN_ISSUES.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/KNOWN_ISSUES.md)
- [HARDWARE_VALIDATION.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/HARDWARE_VALIDATION.md)
- [Sprint 30 checklist](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/docs/SPRINT30_OFFLINE_UPGRADES.md)
- [Real pair radiometric confidence](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/camera_dev/evidence/pair-626-627-radiometry.json)
- [Quality baseline](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/camera_dev/quality_baseline.json)
- [Verified CFA input](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/docs/VERIFIED_CFA_INPUT.md)
- [Matched burst protocol](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e17e2a5/docs/MATCHED_BURST_PROTOCOL.md)

## 3. Research basis and modern Sony feature crosswalk

Sony's ILCE-7M2 specifications state 24.3 effective MP, a 35.8 × 23.9 mm sensor, 6000 × 4000 full-frame large stills, and 14-bit RAW output with uncompressed RAW capability [R1]. Repository decoder dimensions differ from the catalog output: use actual active sensor margins and output crop rather than assuming a hard-coded identical shape.

The Wronski et al. handheld multi-frame SR work demonstrates direct RGB reconstruction from aligned CFA bursts using natural subpixel hand jitter [R2]. It was developed for mobile hardware and does not prove the same throughput or quality for this camera. Hasinoff et al. demonstrate fixed-exposure RAW burst photography for noise reduction and dynamic range [R3]. Later low-light and bracketed HDR work supports adaptive exposure strategies [R4–R5]. Use the physical model of sensor measurements and independent truth, not an image generator.

| Benchmark feature | Implementation direction for Omega | Limitation / decision |
|---|---|---|
| Sony α1 II Pixel Shift Multi Shoot, 4 or 16 RAWs [R6] | Handheld natural-jitter CFA reconstruction, per-tile uncertainty | No precision IBIS actuation assumed. Sony's described workflow combines on computer; Omega must not claim native equivalence until qualified. |
| Sony α1 II composite RAW NR 4–32 frames [R7] | Adaptive verified stack 4–32, scene-motion masks | Existing adapter 2–8 cap; bigger capture counts do not establish backend capacity. |
| Sony α7R VI multi-shot HDR [R8] | Scene-referred exposure ratios, clipping and motion masks, linear master | Bracketed subject motion may require single anchor. |
| Sony α7R V focus bracket 2–299 positions [R9] | Lens-specific calibrated focal increments, near-to-far fusion | Use verified lens commands only, or guide manual focus. No 299-shot support assumed. |
| Sony α1 II pre-capture [R10] | Explore bounded preview history or supported capture APIs | Preview frames are not full resolution RAW. Native pre-trigger RAW behavior is unsupported until proven. |
| Sony α1 II recognition classes and eye AF [R11] | Lightweight offline subject ROI suggestions and tracking | Newer native AF compute/hardware cannot be copied; app recognition is not replacement of camera's AF algorithm. |
| Computational high-resolution / extended resolution | 24 MP native, 48 MP candidate, 96 MP aspirational real-sample reconstruction | Never claim 96 MP resolving power from image dimensions. |
| Photo layering (additional Omega feature, not represented as Sony native layer parity) | RAW/source layers, HDR layers, focus layers, confidence maps, regional detail/noise/adjustment layers, undo/redo | Keep layered project and original files; export a reference and flattened derivative. |

### Research bibliography (research anchors, not per-item performance evidence)

- **R1.** Sony, ILCE-7M2 camera specifications: https://www.sony.com/electronics/support/e-mount-body-ilce-7-series/ilce-7m2/specifications
- **R2.** Wronski et al., *Handheld Multi-Frame Super-Resolution*, ACM Transactions on Graphics/SIGGRAPH 2019: https://research.google/pubs/handheld-multi-frame-super-resolution/ and https://arxiv.org/abs/1905.03277
- **R3.** Hasinoff et al., *Burst Photography for High Dynamic Range and Low-Light Imaging on Mobile Cameras*, SIGGRAPH Asia 2016: https://research.google/pubs/burst-photography-for-high-dynamic-range-and-low-light-imaging-on-mobile-cameras/
- **R4.** Google Research, *Handheld Mobile Photography in Very Low Light*: https://research.google/pubs/handheld-mobile-photography-in-very-low-light/
- **R5.** Google Research, *HDR+ with Bracketing on Pixel Phones*: https://www.research.google/blog/hdr-with-bracketing-on-pixel-phones/
- **R6.** Sony ILCE-1M2 Pixel Shift Multi Shoot Help Guide: https://helpguide.sony.net/ilc/2440/v1/en/contents/0414M_pixel_shift_shooting.html
- **R7.** Sony ILCE-1M2 NR Shooting Settings: https://helpguide.sony.net/ilc/2440/v1/en/contents/231h_nr_shoot_setting.html
- **R8.** Sony ILCE-7RM6 Shooting for HDR: https://helpguide.sony.net/ilc/2620/v1/en/contents/251h_shoot_for_hdr_setting.html
- **R9.** Sony ILCE-7RM5 Focus Bracket: https://helpguide.sony.net/ilc/2230/v1/en/contents/TP1000669436.html?search=focus+bracket
- **R10.** Sony ILCE-1M2 Pre-Capture Settings: https://helpguide.sony.net/ilc/2440/v1/en/contents/231h_pre_capture.html
- **R11.** Sony ILCE-1M2 Recognition Target: https://helpguide.sony.net/ilc/2440/v1/en/contents/211h_recognition_target.html
- **R12.** EMVA 1288 General, Release 4.0 (photon transfer, noise, linearity and camera characterization): https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf
- **R13.** Imatest, validating slanted-edge SFR/MTF: https://www.imatest.com/imaging/validating_slanted_edge/
- **R14.** Imatest, limitations of slanted-edge MTF: https://docs.imatest.com/kb/slanted-edge-mtf-why-it-doesn-t-tell-the-whole-story
- **R15.** Adobe Digital Negative format and reference information: https://helpx.adobe.com/camera-raw/desktop/dng-and-file-formats/digital-negative.html

These are selected public primary/technical sources retrieved for this specification, not 1,000 separately sourced papers. Individual proposals are engineering designs that must be tested on Omega.

## 4. Proposed universal handheld architecture

```mermaid
flowchart TD
    A[Original ARWs + capture metadata] --> B[Verified decoder and session integrity]
    B --> C[Black/white, defect, noise and optical calibration]
    C --> D[Sharp reference selection]
    D --> E[Global transform hypotheses + holdout comparison]
    E --> F[Local geometry, parallax, occlusion and motion]
    F --> G[Radiometry, phase diversity and confidence]
    G --> H{Mode decision by evidence}
    H --> I[Reference only / single-frame restore]
    H --> J[Matched RAW noise reduction]
    H --> K[Joint CFA super-resolution]
    H --> L[HDR / focus stack]
    H --> M[Multi-position panorama]
    I --> N[Non-destructive linear layer graph]
    J --> N
    K --> N
    L --> N
    M --> N
    N --> O[Quality and provenance gates]
    O --> P[Atomic master and optional rendered derivative]
```

### 4.1 Shared observation model

In simplified notation for input frame i, channel c:

- Observed sensor sample y(i,p) = clip(g(i,c) × A(i,p) [PSF(i,c) ∗ W(i) X(c)] + b(i,c) + noise(i,p)).
- X is the latent scene at the chosen reference viewpoint; W includes calibrated distortion, global transformation, local warp and visibility. A integrates the projected pixel footprint and selects the actual CFA sample. g is calibrated exposure gain, b the black offset.
- The solver minimizes weighted robust reprojection residual plus bounded physically appropriate regularization. Use confidence weights from occlusion, optical blur, phase coverage and photometric uncertainty. Saturated or invisible samples contribute no fictitious observation.
- Variance model: var(y) ≈ a × max(signal,0) + b, measured per phase, ISO and capture mode. For independent normalized weights, N_eff = (Σw)^2 / Σ(w²). Ideal SNR gain is √N_eff, not √raw frame count for rejected/unequal/correlated observations.
- Local source-to-reference inverse coordinate and reference-to-source return mapping must be explicit. A forward-backward inconsistency larger than calibrated tolerance is grounds to mask. Set a candidate engineering target of median ≤0.10 native pixel and 95th percentile ≤0.25 pixel on accepted, texture-supported tiles; calibrate using ground truth before enabling.
- Geometry model order: translation → similarity → affine → homography → locally regularized flow/plane mesh, choosing the least complex model meeting spatial holdout residual. Disoccluded or unstable regions use reference only. For deliberate panorama, change canvas only with user intent.

### 4.2 Proposed reusable contracts (names are proposals)

- `CaptureSessionManifest`: firmware, lens identity, real focal length, aperture, exposure, ISO, focus identity and uncertainty, capture timestamp, file hash, decoder format, CFA origin, readback state, user intent and confirmed file closure.
- `RegistrationResult`: chosen reference, source/target coordinate conventions, global transform, dense or tiled local field, valid mask, occlusion mask, motion mask, covariance, held-out residuals, overlap, confidence and rejection reasons. Keep per-frame data immutable.
- `CalibrationProfile`: body/lens identifiers, ISO/exposure/focus/focal/aperture domain, black/white phase values, noise fit, defect and shading maps, PSF and uncertainty, dates, hashes.
- `ReconstructionResult`: native reference, candidate master, per-pixel support count, noise variance, source index, fallback mask, sampling conditioning, qualified resolution map, comparison metrics, and exact pipeline version.
- `LayerGraph`: immutable source references, orientation/canvas coordinates, adjustment and blend nodes, masks, transform dependencies, version history, master versus creative-derivative label.
- `QualityDecision`: predecessor SHA and feature toggle, identical inputs and renderer, metrics/thresholds by fixture, gate pass/fail, physical evidence level and reasons.

### 4.3 Camera resource reality

6024×4024 decoded samples × 2 B ≈ 48.5 MB (46.2 MiB) per uint16 mosaic, 16 such buffers ≈ 776 MB before processing overhead. A 12000×8000 RGB uint16 candidate alone occupies 576 MB, before masks/warps/variance or source arrays. These are arithmetic estimates, not measured camera memory. A camera-side 96 MP mode cannot be presumed feasible. Use row streams, disk-backed tiles, small synchronized previews, explicit RAM/space admission, measured conservative budgets, and separate low-risk camera-only native resolution mode. Port reference kernels only after physical resource profiling and full-resolution numeric parity. Do not use swap/root/firmware changes to disguise unmet capacity.

## 5. Implementation sequence

The 1,000 IDs in Section 8 are stable, not a claim of a linear 1,000-release execution order. Dependencies outrank ID order. P0 = essential quality/safety dependency; P1 = substantive enhancement after prerequisites; P2 = optional/conditional/capability exploration. Every module defaults to proposed/unimplemented work unless the current named function already covers the action; in that case upgrade, integrate or qualify it rather than duplicate.

### Release waves with stop/go gates

| Wave | Priority scope | Stop/go criteria |
|---|---|---|
| W0: Evidence & baseline | Matched dataset, decoder parity, capability inventory, safe transactions, physical protocol and strict gate. | Same revision runs current tests; frozen fixtures and predecessor reference. Controlled physical work only with explicit authorization. |
| W1: Universal geometry | Reference selection, capture scheduler, translation, similarity, affine/homography, local warps, parallax, confidence, exposure normalization. | Known-transform and real matched handheld holdouts meet declared residuals; no false accepted mismatched pairs; preserve reference frame. |
| W2: Accurate RAW noise reduction | Calibration, support masks, variance weights, reference fallback, dark/flat tests, tiled pipeline. | Target ≥2× SNR on four independent static frames when supported, protect resolution/motion; actual camera resource ceiling known. |
| W3: Genuine detail | PSF, sampled-area forward model, sampling diversity, inverse solver, demosaic, 48/96 MP grid candidates, resolution map. | Real chart resolution corroborates synthetic truth; artifact and strict gates pass; unsupported cells fallback; no enlargement claim without evidence. |
| W4: Computational capture | HDR, focus bracket and stacking, street/night/portrait, flash, panorama, multi-row mosaic. | Validate every mode separately against best single frame and predecessor with masked dynamic regions. |
| W5: Layered photos & rendering | Source graph, selective masks, local layer adjustments, linear masters, history and review. | Deterministic rendering and provenance; no irreversible change to ARW; clear scientific vs creative output. |
| W6: Camera-native hardening | Standalone bounded Java/native port, UI, physical tests, modern-feature equivalents. | Actual 4.01 performance/compatibility measured, safe restoration, device profiling and user-approved install. Physically unavailable features remain off. |

High-value initial sequence: reproduce prior gates → capture matched handheld evidence → select reference → multiscale translation + transform model comparison → local flow and parallax → motion/overlap masks and radiometry → calibrate noise and lens PSF → physically correct inverse model → native RAW noise mode → 48 MP qualified candidate. The later 96 MP variant should not block useful quality improvement on native-sized output.

## 6. Validation/acceptance protocol for every ID

Each ID is a distinct **task specification**, not a verified result. For each implementation, use the listed integration files, implement the action, run one focused positive fixture and one adversarial/invalid-input fixture tailored to the action, and evaluate the module acceptance criterion. Record outcome on existing requirement traceability artifacts rather than silently overwriting the 1,547 existing requirements. Where a task already exists, record overlap/extend/qualify vs new. Do not duplicate stable functionality.

### 6.1 Comparison contract

- Predecessor A = last qualified commit, B = A plus exactly one proposed change/feature toggle, identical source files/settings/rendering unless measuring capture policy (paired repeated sessions). Compare both to stock camera output or conservative single ARW where appropriate. Save hashes and parameters. Include nonselected cases and failures.
- Capture improvements: run matched randomized or alternating A/B shooting sessions (not same files when acquisition differs), same scene/light/lens/focal/aperture and adequate independent repetitions. Report median, p95 and bootstrap paired confidence interval where applicable.
- Algorithm improvements: same raw input burst, fixed crop, field of view, display transfer function, noise scale and evaluation ROIs; no resizing advantage. Reserve frozen holdout scenes and synthetic scenes with independently generated ground truth. No visual-only quality claim on unmatched photos.
- Scientific metrics: RMS DN / phase RMS, false-chroma RMS, MTF50/MTF10, line pairs per picture height, contrast transfer, ringing/overshoot, variance and SNR, clipping, color error (CIEDE2000), ghosting and boundary leakage, overlap, geometry and native footprint, qualified support, latency/RSS/battery, source integrity.
- A useful requirement must demonstrate a scoped benefit where applicable (target 2× relevant metric wherever achievable). For support tasks the evidence is a passing invariant, measurable reduction in failure/resource demand, or enabling validated photographic improvements.
- Reject rather than average away any tracked metric regression. Run exact repository gate commands:
  ```sh
  python -m pytest -q
  sh test.sh
  python camera_dev/regression_gate.py
  ```
  Verify current thresholds from source before execution. No tests were run as part of authoring this specification.
- Use evidence labels: Proposed → Host contract → Independent synthetic holdout → Matched real RAW holdout → Camera hardware validated → Field qualified. A mode can be camera capture + offline processing, but must label this accurately.

### 6.2 Handheld fixture matrix for user's two lenses

Start with 3–5 handheld scenes from each category, several repeated bursts per scene, and expand to independent sessions; do not use arbitrary copies of the same frame as independent truth. Keep fixture storage budget clear (uncompressed RAW sequences are large). Controlled optical/flat/dark reference data may use suitable support and safe lighting for measurement, but actual production use must not require a tripod.

| Set | User capture protocol | Key measurements |
|---|---|---|
| A — Static chart | GM II at 24/35/50/70 mm; f/2.8, 4, 5.6, 8, 11; 50mm f/1.8, 2.8, 4, 5.6, 8, 11; repeat selected cells | Slanted edges at center and corners, Siemens star, fine texture, color swatches, calibrated target distance, motion blur. |
| B — Handheld urban | 4/8/16 RAWs of building façade, locked focal length, exposure and focus; mild natural sway and modest deliberate shifts | Global and tile residual, true resolution, frame overlap, aliasing, partial-support percentage. |
| C — Parallax | Nearby sign or railing plus distant building; small side-step and forward movement | Moving depth boundary leakage, correct refusal, reference-perspective protection. |
| D — Street/portrait | Walking people, cars, portrait eye and hair; short exposures appropriate to motion | Sharp keeper rate, ghost rate, eye ROI clarity, edge occlusion. |
| E — Night | Static signage plus people/vehicles; ISO and exposure series | Noise at equal rendering, color drift, clipping, motion masks. |
| F — HDR/focus | Backlit window/bright street sign with brackets; separate near-to-far focus steps | Recoverable stops, focus coverage, breathing and boundaries. |
| G — Calibration | Housing safely covered for dark frames; even flat-field exposures across signal levels/ISO | Phase black, white, noise, PRNU, defects, repeatability; EMVA-inspired procedures, no claim of full certification. |
| H — Mosaic | Freehand overlapping horizontal and multi-row photographs | Real scene coverage, angular sampling, straightness, seams, parallax. |

For a first practical static burst: Manual exposure, RAW, fixed aperture, short enough shutter for your hands, fixed ISO and focus, five to eight frames; repeat at ISO 100/1600/6400 as scenes allow. Repository protocol illustrates f/5.6 and 1/250s, not universal settings. Keep Sony's normal stabilization behavior and do not command sensor movement. Capture a separate best single shot for each session, record intentional movement and keep all originals. Separate testing captures with differing settings rather than treat them as matched bursts. Reframing across distant viewpoints should route to panorama or independent-best-frame when no useful correspondence exists.

### 6.3 Required evidence record per work package

```json
{
  "id": "OMG-HH-0001",
  "predecessor_commit": "<actual sha>",
  "candidate_commit": "<actual sha>",
  "existing_requirement_ids": [],
  "status": "proposed",
  "feature_flag": "<candidate opt-in>",
  "input_hashes": [],
  "device": "ILCE-7M2 firmware 4.01",
  "evidence_level": "proposed",
  "primary_metric": "<module criterion and measured unit>",
  "predecessor_metric": null,
  "candidate_metric": null,
  "ratio": null,
  "non_regression_metrics": {},
  "positive_fixture": "<task-specific matched/synthetic test>",
  "negative_fixture": "<task-specific invalid/adversarial test>",
  "tests": [],
  "gate_pass": null,
  "physical_verified": false,
  "limitations": [],
  "fallback": "reference_or_qualified_previous_path"
}
```

## 7. Photo-layer specification (reference architecture)

Layers should be data-linked rather than destructive copies. Raw source layers preserve actual captures; registration layers store transforms; focus layers hold source selections and depth confidence; noise layers contain calibrated processing and variance; HDR layers use exposure and clipping masks; resolution layers include sample support; detail layers store measured PSF/restoration recipe; color/exposure layers are reversible. Moving subject layers should reference one valid exposure where alternative frames disagree. User brush/gradient/luminance masks must intersect validity before any science-mode fusion. Creative blend modes belong to a clearly labeled derivative.

Default visible layer stack significance:
1. Immutable reference ARW + calibrated linear decode (always recoverable).
2. Registered auxiliary RAW exposures (only confirmed corresponding observations).
3. Evidence mask and source confidence (mandatory for composite mode).
4. Scientific reconstruction (native/noise/SR/HDR/focus), chosen by support.
5. Local opt-in measured optical correction and detail restoration.
6. Non-destructive adjustment layers, white balance, exposure, color, creative grade.
7. Flattened linear master and optional display derivative, both hash-linked to source graph.

Photo layers are an Omega proposal, not a claim that current Sony firmware supports Photoshop-like layers. Camera UI should render bounded thumbnails/tile previews and source toggles; full-resolution layered rendering is conditional on physical memory and write budgets.

## 8. The 1,200-item development ledger

Use each numbered item as a separate small commit/experiment or qualification checkpoint. The module includes source anchors, benefit objective, routing priority and shared acceptance tests. Source links are integration candidates, not claims of fully reviewed internals. The individual numbered text is the concrete deliverable; fulfill it with the comparison/positive/negative test contract in Section 6, and use the module's acceptance target. Do not mark an item done on the basis of code existence alone. All entries below are **proposed**.


### M001 — Reference-frame selection (P0) · OMG-HH-0001–0010

**Existing integration anchors:** [AlphaRawStackQuality.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawStackQuality.java), [guarded_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/guarded_stack.py).

**Benefit and acceptance:** Choose the anchor that preserves subject and framing; false best-frame selections ≤ half baseline on labeled bursts. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0001** — Normalize sharpness by local signal noise before scoring.

- **OMG-HH-0002** — Rank tiles by edge contrast across several spatial frequencies.

- **OMG-HH-0003** — Distinguish directional shake from defocus using edge orientation response.

- **OMG-HH-0004** — Exclude saturated and clipped patches from anchor score.

- **OMG-HH-0005** — Reject captures with severe partial occlusion using support coverage.

- **OMG-HH-0006** — Prioritize selected subject ROI over high-contrast background.

- **OMG-HH-0007** — Score frame border retention against intended framing.

- **OMG-HH-0008** — Resolve close scores using motion consistency and exposure match.

- **OMG-HH-0009** — Detect duplicate captures by source hash and unique sequence index.

- **OMG-HH-0010** — Return ranked anchors with reason codes and manual override.



### M002 — Burst capture scheduler (P0) · OMG-HH-0011–0020

**Existing integration anchors:** [AlphaStackCapture.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java), [Sequencer.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/Sequencer.java).

**Benefit and acceptance:** Capture useful samples instead of a rigid burst; ≥2× effective usable-frame count on difficult static sequences if attainable. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0011** — Introduce 3/5/8/16/32-frame profiles subject to observed API limits.

- **OMG-HH-0012** — Stop when incremental confidence-weighted detail gain plateaus.

- **OMG-HH-0013** — Measure capture-to-write cadence before requesting another exposure.

- **OMG-HH-0014** — Set a hard maximum time per burst and cancel safely.

- **OMG-HH-0015** — Adapt shutter time to estimated camera and scene motion.

- **OMG-HH-0016** — Retain exposure and focus readbacks before each frame.

- **OMG-HH-0017** — Detect capture gaps from monotonic timestamps.

- **OMG-HH-0018** — Reduce frame count when buffer or battery reserve is low.

- **OMG-HH-0019** — Reacquire failed shots only within motion and time budget.

- **OMG-HH-0020** — Commit ordered manifest after every confirmed file close.



### M003 — Global translation (P0) · OMG-HH-0021–0030

**Existing integration anchors:** [cfa_registration.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_registration.py), [AlphaRawStackQuality.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawStackQuality.java).

**Benefit and acceptance:** Reduce translation residuals by 50% where baseline is weak; goal median ≤0.10 native px on valid tiles. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0021** — Coarse integer search over green-only downsampled pyramids.

- **OMG-HH-0022** — Apply apodization to reduce FFT wraparound edge peaks.

- **OMG-HH-0023** — Normalize phase correlation against local signal variance.

- **OMG-HH-0024** — Fit sinc response around the correlation peak.

- **OMG-HH-0025** — Estimate shift using independent gradients for cross-check.

- **OMG-HH-0026** — Reject secondary peak ambiguity with calibrated peak ratio.

- **OMG-HH-0027** — Refine using robust Lucas-Kanade in native coordinates.

- **OMG-HH-0028** — Measure interpolation bias with known fractional offsets.

- **OMG-HH-0029** — Propagate per-axis covariance into downstream fusion.

- **OMG-HH-0030** — Detect phase-wrap errors with reverse registration.



### M004 — Rotation and scale (P0) · OMG-HH-0031–0040

**Existing integration anchors:** [cfa_registration.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_registration.py), [handheld_overlay.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/handheld_overlay.py).

**Benefit and acceptance:** Recover rotation and changes of shooting distance without distorting reference perspective. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0031** — Estimate rotation from log-polar frequency correlations.

- **OMG-HH-0032** — Fit similarity transform to robustly matched features.

- **OMG-HH-0033** — Exclude rotation outliers by spatially distributed RANSAC.

- **OMG-HH-0034** — Estimate scale with calibrated focal length prior.

- **OMG-HH-0035** — Detect cross-frame zoom change using actual EXIF focal length.

- **OMG-HH-0036** — Refine transform over a coarse-to-fine gradient objective.

- **OMG-HH-0037** — Center coordinate transforms on active sensor origin.

- **OMG-HH-0038** — Compare predicted and observed local residual directions.

- **OMG-HH-0039** — Reject scale uncertainty that makes resolution gain unsupported.

- **OMG-HH-0040** — Validate synthetic rotations and freehand near/far camera movement.



### M005 — Affine and projective alignment (P0) · OMG-HH-0041–0050

**Existing integration anchors:** [handheld_overlay.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/handheld_overlay.py), [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py).

**Benefit and acceptance:** Select the simplest sufficient model based on held-out residual rather than visual fit. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0041** — Fit translation/similarity/affine/homography to same correspondences.

- **OMG-HH-0042** — Split correspondences into spatially separated fitting and holdout sets.

- **OMG-HH-0043** — Reject homographies with extreme projective denominators.

- **OMG-HH-0044** — Evaluate corner distortion relative to reference geometry.

- **OMG-HH-0045** — Measure affine shear as evidence of tilt or model mismatch.

- **OMG-HH-0046** — Enforce positive local Jacobian and bounded anisotropy.

- **OMG-HH-0047** — Use robust reprojection loss rather than raw match count.

- **OMG-HH-0048** — Penalize more flexible models with complexity and holdout error.

- **OMG-HH-0049** — Retain valid projected footprint instead of padding unknown pixels.

- **OMG-HH-0050** — Reject models with poor spatial coverage despite high inlier count.



### M006 — Local registration (P0) · OMG-HH-0051–0060

**Existing integration anchors:** [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py), [cfa_registration.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_registration.py).

**Benefit and acceptance:** Halve residuals on nonplanar scenes without merging across depth boundaries. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0051** — Seed local tiles using the accepted global transform.

- **OMG-HH-0052** — Search residual translation on overlapping texture-adaptive tiles.

- **OMG-HH-0053** — Estimate local affine field where rotation varies spatially.

- **OMG-HH-0054** — Use edge-aware interpolation of confident tile displacements.

- **OMG-HH-0055** — Estimate dense flow in linear normalized green proxies.

- **OMG-HH-0056** — Compare forward and backward flow for consistency.

- **OMG-HH-0057** — Detect local foldovers with mesh Jacobian.

- **OMG-HH-0058** — Reject low texture tiles with underdetermined displacement.

- **OMG-HH-0059** — Propagate tile variance into inverse reconstruction weights.

- **OMG-HH-0060** — Evaluate held-out feature residuals within each spatial cell.



### M007 — Parallax and depth boundaries (P0) · OMG-HH-0061–0070

**Existing integration anchors:** [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py), [handheld_overlay.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/handheld_overlay.py).

**Benefit and acceptance:** Protect foreground edges and recover background only where physically aligned. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0061** — Cluster correspondences by residual motion into depth-like planes.

- **OMG-HH-0062** — Fit independent local transforms for dominant planes.

- **OMG-HH-0063** — Segment discontinuities from flow and reference edges.

- **OMG-HH-0064** — Assign multiple transform hypotheses in overlapping neighborhoods.

- **OMG-HH-0065** — Detect disocclusion using bidirectional visibility checks.

- **OMG-HH-0066** — Expand invalid masks by measured blur footprint near depth steps.

- **OMG-HH-0067** — Use reference-only color at unresolved foreground boundaries.

- **OMG-HH-0068** — Constrain mesh smoothing to same-plane neighbors.

- **OMG-HH-0069** — Render registration confidence as a per-pixel uncertainty map.

- **OMG-HH-0070** — Test indoor near-object plus distant-window geometry.



### M008 — Motion segmentation (P0) · OMG-HH-0071–0080

**Existing integration anchors:** [AlphaMotion.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaMotion.java), [guarded_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/guarded_stack.py).

**Benefit and acceptance:** Halve gross ghost rate against unmasked merge on labeled street subjects. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0071** — Compute exposure-normalized residual in motion-aware scale space.

- **OMG-HH-0072** — Fit static-background motion hypothesis before labeling subjects.

- **OMG-HH-0073** — Distinguish moving subjects from global camera shake.

- **OMG-HH-0074** — Create connected moving-object components across time.

- **OMG-HH-0075** — Use forward-backward uncertainty to catch partial occlusion.

- **OMG-HH-0076** — Dilate dynamic masks proportional to residual and PSF.

- **OMG-HH-0077** — Protect faces and hands as cohesive reference-frame regions.

- **OMG-HH-0078** — Reject repeated periodic movement mistaken for aligned texture.

- **OMG-HH-0079** — Quantify motion-boundary false negatives on labeled silhouettes.

- **OMG-HH-0080** — Persist per-frame reason and source selection map.



### M009 — Frame overlap and framing (P0) · OMG-HH-0081–0090

**Existing integration anchors:** [handheld_overlay.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/handheld_overlay.py), [AlphaGeometryRows.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaGeometryRows.java).

**Benefit and acceptance:** No default clipping of the reference composition; valid support tracked pixel by pixel. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0081** — Transform each sensor footprint to reference coordinates.

- **OMG-HH-0082** — Compute per-frame intersection and union coverage.

- **OMG-HH-0083** — Track overlap by tile and phase rather than single percentage.

- **OMG-HH-0084** — Keep reference corners even where no auxiliary samples exist.

- **OMG-HH-0085** — Offer optional explicit common-overlap crop with retained-pixel percentage.

- **OMG-HH-0086** — Detect unknown pixels separately from black content.

- **OMG-HH-0087** — Guarantee no extrapolated edge is labeled observed.

- **OMG-HH-0088** — Score reference alternatives by coverage and subject importance.

- **OMG-HH-0089** — Warn if intended resolution is supported only in central area.

- **OMG-HH-0090** — Produce separate coverage and output confidence masks.



### M010 — Photometric alignment (P0) · OMG-HH-0091–0100

**Existing integration anchors:** [AlphaExposureMatch.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaExposureMatch.java), [guarded_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/guarded_stack.py).

**Benefit and acceptance:** Halve false motion caused by exposure disagreement without suppressing real motion. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0091** — Estimate exposure ratio from metadata and observed linear samples.

- **OMG-HH-0092** — Fit robust gain per CFA phase excluding clipped/black values.

- **OMG-HH-0093** — Estimate additive offset independently from gain.

- **OMG-HH-0094** — Use patchwise residual gain to detect lens shading mismatch.

- **OMG-HH-0095** — Distinguish illumination change from frame-wide gain change.

- **OMG-HH-0096** — Reject flicker and flash frames from fixed-exposure fusion.

- **OMG-HH-0097** — Normalize calibrated variances into common exposure units.

- **OMG-HH-0098** — Retain source high-light clipping as missing evidence.

- **OMG-HH-0099** — Compare independent holdout tiles for radiometric residual.

- **OMG-HH-0100** — Block incompatible aperture changes unless optical model is validated.



### M011 — Subpixel sampling diversity (P0) · OMG-HH-0101–0110

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [cfa_registration.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_registration.py).

**Benefit and acceptance:** Maximize genuinely independent sampling positions; avoid unsupported enlargement. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0101** — Build two-dimensional fractional-phase occupancy histogram.

- **OMG-HH-0102** — Score independent observations with weighted effective sample count.

- **OMG-HH-0103** — Measure phase occupancy separately for four Bayer lattices.

- **OMG-HH-0104** — Reject repeated identical shifts from spatial resolution credit.

- **OMG-HH-0105** — Measure local inverse operator singular value bounds.

- **OMG-HH-0106** — Select candidate frames that improve condition number.

- **OMG-HH-0107** — Add acquisition guide based on missing offset directions without actuator commands.

- **OMG-HH-0108** — Estimate aliasing risk when offsets cluster along one axis.

- **OMG-HH-0109** — Compute minimum required support per output tile.

- **OMG-HH-0110** — Publish 24/48/96 MP mode only where coverage and truth tests qualify.



### M012 — CFA forward model (P0) · OMG-HH-0111–0120

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [cfa_translation.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_translation.py).

**Benefit and acceptance:** Reduce forward prediction error on independently integrated physical and synthetic samples. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0111** — Retain active sensor margins and CFA origins in coordinate transforms.

- **OMG-HH-0112** — Integrate finite pixel area instead of point-sampling approximation.

- **OMG-HH-0113** — Compose optical PSF with sample footprint in correct order.

- **OMG-HH-0114** — Model geometric warp in continuous latent coordinates.

- **OMG-HH-0115** — Use channel-specific clipping and black-level offsets.

- **OMG-HH-0116** — Weight quantization uncertainty for compressed ARW samples.

- **OMG-HH-0117** — Construct adjoint consistent with forward operator.

- **OMG-HH-0118** — Run inner-product numerical check for adjoint correctness.

- **OMG-HH-0119** — Use independent high-resolution renderer for validation.

- **OMG-HH-0120** — Calibrate no-motion zero-noise identity on real chart.



### M013 — Super-resolution solver (P0) · OMG-HH-0121–0130

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [reconstruction.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/reconstruction.py).

**Benefit and acceptance:** 48 MP and 96 MP candidates; require actual verified frequency gain, not dimensions alone. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0121** — Generalize latent grid to selectable 1x 1.414x and 2x linear density.

- **OMG-HH-0122** — Solve robust weighted inverse problem with explicit regularizer.

- **OMG-HH-0123** — Use multigrid or preconditioned conjugate gradients for convergence.

- **OMG-HH-0124** — Initialize high-resolution grid from conservative single RAW interpolation.

- **OMG-HH-0125** — Integrate nonuniform observed subpixel coordinates directly.

- **OMG-HH-0126** — Apply regularization adapted to uncertainty not scene semantics.

- **OMG-HH-0127** — Enforce nonnegative physically valid radiance constraints.

- **OMG-HH-0128** — Stop iterations based on held-out residual and detail convergence.

- **OMG-HH-0129** — Reject output pixels lacking well-conditioned observations.

- **OMG-HH-0130** — Label each mode with measured resolving power and fallback native resolution.



### M014 — Robust restoration priors (P1) · OMG-HH-0131–0140

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [refinement.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/refinement.py).

**Benefit and acceptance:** Preserve real fine textures and avoid edge hallucination. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0131** — Compare Charbonnier and Huber robust observation losses.

- **OMG-HH-0132** — Use noise-calibrated anisotropic total variation in smooth areas.

- **OMG-HH-0133** — Preserve corner features with directional structure tensors.

- **OMG-HH-0134** — Relax smoothness around repeatable fine texture only.

- **OMG-HH-0135** — Set prior strength from independent noise calibration.

- **OMG-HH-0136** — Avoid cross-channel detail transfer unsupported by CFA samples.

- **OMG-HH-0137** — Estimate prior bias on synthetic line pairs.

- **OMG-HH-0138** — Guard against staircasing on smooth gradient ramps.

- **OMG-HH-0139** — Measure high-frequency hallucination on blank charts.

- **OMG-HH-0140** — Reject parameter sets that regress baseline MTF or false chroma.



### M015 — Multiscale burst fusion (P1) · OMG-HH-0141–0150

**Existing integration anchors:** [cfa_multiscale.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_multiscale.py), [AlphaMergeWeights.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaMergeWeights.java).

**Benefit and acceptance:** Increase usable low-band support without reducing native edge detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0141** — Estimate alignment uncertainty per frequency band.

- **OMG-HH-0142** — Split signal using calibrated symmetric low-pass filters.

- **OMG-HH-0143** — Merge only supported frequency components from auxiliaries.

- **OMG-HH-0144** — Preserve high-frequency anchor where local shifts uncertain.

- **OMG-HH-0145** — Compute robust residual weighting per pyramid band.

- **OMG-HH-0146** — Apply spatially varying band thresholds from local SNR.

- **OMG-HH-0147** — Prevent reconstruction seams across changing band decisions.

- **OMG-HH-0148** — Account for filter overlap during noise variance propagation.

- **OMG-HH-0149** — Compare against simple mean and native reference on independent textures.

- **OMG-HH-0150** — Expose per-band auxiliary contribution in report.



### M016 — Resolution confidence (P0) · OMG-HH-0151–0160

**Existing integration anchors:** [resolution_review.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/resolution_review.py), [detail_review.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail_review.py).

**Benefit and acceptance:** Distinguish nominal pixel count from resolved detail and local failure. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0151** — Compute local effective Nyquist bound from sample distribution.

- **OMG-HH-0152** — Measure MTF in cycles per native pixel and line pairs per image height.

- **OMG-HH-0153** — Calculate confidence from registration covariance and PSF.

- **OMG-HH-0154** — Mark native fallback tiles independently of 2x grid.

- **OMG-HH-0155** — Generate frequency-specific support map for high-band confidence.

- **OMG-HH-0156** — Estimate directional resolution anisotropy in each tile.

- **OMG-HH-0157** — Cross-check microtexture transfer using known chart frequencies.

- **OMG-HH-0158** — Detect oversharpen-induced MTF gain using overshoot and ringing.

- **OMG-HH-0159** — Gate high-res label by independent held-out test performance.

- **OMG-HH-0160** — Report percent of frame meeting verified 48/96 MP evidence target.



### M017 — Single-frame demosaicing (P1) · OMG-HH-0161–0170

**Existing integration anchors:** [raw_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_advanced.py), [RawCore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawCore.java).

**Benefit and acceptance:** Reduce zipper and false chroma without smearing actual detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0161** — Benchmark linear baseline against edge-directed interpolation.

- **OMG-HH-0162** — Select interpolation direction from green gradients and noise.

- **OMG-HH-0163** — Use local variance to avoid following random high-ISO edges.

- **OMG-HH-0164** — Reconstruct green before estimating red-green and blue-green residuals.

- **OMG-HH-0165** — Treat diagonal structures with independent directional scoring.

- **OMG-HH-0166** — Preserve saturated edges without false chroma from clipped neighbors.

- **OMG-HH-0167** — Correct sensor phase orientation after crop/rotation metadata.

- **OMG-HH-0168** — Use chroma median only where color residual is unsupported.

- **OMG-HH-0169** — Compare fine colored fabric and monochrome resolution charts.

- **OMG-HH-0170** — Ensure borders use valid same-color support without invented samples.



### M018 — Joint demosaicing and SR (P1) · OMG-HH-0171–0180

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [cfa_registration.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_registration.py).

**Benefit and acceptance:** Exploit complementary Bayer samples directly rather than resampling JPEGs. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0171** — Map raw CFA observations to continuous RGB latent planes.

- **OMG-HH-0172** — Solve green lattices jointly while respecting phase-specific calibration.

- **OMG-HH-0173** — Track color-channel sampling density per high-res cell.

- **OMG-HH-0174** — Estimate chroma with conservative cross-channel structure prior.

- **OMG-HH-0175** — Handle distinct red/blue PSFs without forcing green detail.

- **OMG-HH-0176** — Prevent CFA aliasing under odd-pixel translations.

- **OMG-HH-0177** — Use direct reprojection residual at every observed sample.

- **OMG-HH-0178** — Compare two-stage demosaic/SR against joint estimate.

- **OMG-HH-0179** — Measure false color on oriented high-frequency patterns.

- **OMG-HH-0180** — Fallback to native reference color in ill-conditioned cells.



### M019 — Motion-aware inverse fusion (P0) · OMG-HH-0181–0190

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py).

**Benefit and acceptance:** Keep reconstruction benefit on static regions of handheld mixed-motion scenes. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0181** — Feed local warp fields instead of global shifts to forward operator.

- **OMG-HH-0182** — Account for motion masks inside observation operator.

- **OMG-HH-0183** — Exclude source pixels whose footprint crosses depth discontinuity.

- **OMG-HH-0184** — Handle spatially varying PSFs from shake and focus changes.

- **OMG-HH-0185** — Use confidence-weighted robust data term per observation.

- **OMG-HH-0186** — Reproject latent estimate independently into each original frame.

- **OMG-HH-0187** — Remove persistent residual outliers without suppressing detail.

- **OMG-HH-0188** — Re-estimate local alignment only when validation residual improves.

- **OMG-HH-0189** — Fuse moving objects from selected single-frame source.

- **OMG-HH-0190** — Require reference-only fallback where no correct alternative exists.



### M020 — Tiled inverse processing (P0) · OMG-HH-0191–0200

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [profile_fullframe.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/profile_fullframe.py).

**Benefit and acceptance:** Bound memory and preserve full-resolution quality with no tile seams. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0191** — Compute working-set budget before allocating latent tiles.

- **OMG-HH-0192** — Read source strips lazily rather than keep all decoded arrays resident.

- **OMG-HH-0193** — Size halo from max warp and optical kernel support.

- **OMG-HH-0194** — Use shared global coordinates for tile sampling phase.

- **OMG-HH-0195** — Solve overlapping patches with confidence-weighted consensus.

- **OMG-HH-0196** — Measure edge continuity across tile boundaries.

- **OMG-HH-0197** — Cache reusable sampling coefficients within a bounded LRU.

- **OMG-HH-0198** — Release intermediate variance planes on each completed stripe.

- **OMG-HH-0199** — Compare tiled output against untiled small-scene ground truth.

- **OMG-HH-0200** — Profile 6000x4000 input bursts of 4/8/16 frames with peak RSS.



### M021 — Sensor black and white calibration (P0) · OMG-HH-0201–0210

**Existing integration anchors:** [AlphaSensorCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSensorCalibration.java), [sensor.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/sensor.py).

**Benefit and acceptance:** Improve low-light fidelity and prevent incorrect clipping decisions. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0201** — Measure per-phase black from covered-camera dark sets.

- **OMG-HH-0202** — Estimate row-wise offsets using accessible optical black samples.

- **OMG-HH-0203** — Test black drift over exposure duration and ISO.

- **OMG-HH-0204** — Separate persistent offsets from temporal read noise.

- **OMG-HH-0205** — Measure per-phase saturation behavior across evenly lit exposures.

- **OMG-HH-0206** — Track linearity near sensor ceiling and flag nonlinear ranges.

- **OMG-HH-0207** — Keep visibly clipped samples missing during merge.

- **OMG-HH-0208** — Record camera serial/firmware and condition in calibration file.

- **OMG-HH-0209** — Reject unsupported extrapolation outside calibration domain.

- **OMG-HH-0210** — Verify dark neutrality and highlight color after correction.



### M022 — Sensor noise model (P0) · OMG-HH-0211–0220

**Existing integration anchors:** [noise.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/noise.py), [AlphaSensorCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSensorCalibration.java).

**Benefit and acceptance:** Calibrate per-phase signal variance to enable statistically valid fusion. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0211** — Capture flat pairs over signal and ISO levels using safe settings.

- **OMG-HH-0212** — Fit photon-transfer slope and variance intercept per CFA phase.

- **OMG-HH-0213** — Estimate spatial confidence bands on model parameters.

- **OMG-HH-0214** — Test temporal correlation between adjacent exposures.

- **OMG-HH-0215** — Measure row and column correlated components separately.

- **OMG-HH-0216** — Estimate compression distortion as extra observation error.

- **OMG-HH-0217** — Use shot/read variance in robust likelihood instead of scalar weights.

- **OMG-HH-0218** — Verify model against held-out dark and flat pairs.

- **OMG-HH-0219** — Reject invalid negative variance or unstable fit.

- **OMG-HH-0220** — Propagate calibration uncertainty when choosing merge weights.



### M023 — Sensor defect correction (P1) · OMG-HH-0221–0230

**Existing integration anchors:** [sensor.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/sensor.py), [AlphaImpulseGuard.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaImpulseGuard.java).

**Benefit and acceptance:** Halve persistent and transient defect counts without erasing stars or texture. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0221** — Build persistent dark hot-pixel map from repeated captures.

- **OMG-HH-0222** — Build weak-response map from normalized flat sequences.

- **OMG-HH-0223** — Separate cosmic-like transient outliers from fixed defects.

- **OMG-HH-0224** — Classify hot columns and rows distinctly from isolated pixels.

- **OMG-HH-0225** — Interpolate defects only from matching CFA phase neighbors.

- **OMG-HH-0226** — Prefer independently aligned valid source for damaged pixel.

- **OMG-HH-0227** — Track defect stability over ISO and exposure duration.

- **OMG-HH-0228** — Protect legitimate isolated highlights with repeatability checks.

- **OMG-HH-0229** — Mark repaired locations in provenance mask.

- **OMG-HH-0230** — Test defect recall and false replacement on real and injected faults.



### M024 — RAW decoder integrity (P0) · OMG-HH-0231–0240

**Existing integration anchors:** [RawFile.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawFile.java), [verified_arw.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/verified_arw.py).

**Benefit and acceptance:** Expand evidence beyond existing compressed decoder parity; zero sample mismatch on supported formats. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0231** — Acquire original firmware 4.01 uncompressed RAW fixture with permission.

- **OMG-HH-0232** — Compare active-area decoding byte-for-byte with independent LibRaw reference.

- **OMG-HH-0233** — Check strides and row padding using edge-position samples.

- **OMG-HH-0234** — Validate per-phase black and white metadata against independent parser.

- **OMG-HH-0235** — Test orientation without changing sensor order.

- **OMG-HH-0236** — Verify clipped and extreme code values in compressed decoder.

- **OMG-HH-0237** — Fuzz truncated and corrupt file lengths without writing originals.

- **OMG-HH-0238** — Distinguish decoded raw dimensions from exported crop dimensions.

- **OMG-HH-0239** — Track optical-black availability per ARW variant.

- **OMG-HH-0240** — Reject unsupported compression variants with precise diagnostic.



### M025 — Optical PSF calibration (P0) · OMG-HH-0241–0250

**Existing integration anchors:** [optical_validation.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optical_validation.py), [optics.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optics.py), [AlphaLensCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaLensCalibration.java).

**Benefit and acceptance:** Measure actual GM II and 50mm blur kernels; qualify deconvolution only where recoverable. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0241** — Capture centered and corner slanted edges at 24/35/50/70mm.

- **OMG-HH-0242** — Repeat GM II chart series at f/2.8 f/4 f/5.6 f/8 f/11.

- **OMG-HH-0243** — Capture 50mm chart at f/1.8 through f/11.

- **OMG-HH-0244** — Use short shutter and repeated handheld sharpest references for field data.

- **OMG-HH-0245** — Use optional controlled support only for laboratory reference not required field use.

- **OMG-HH-0246** — Extract radially and tangentially oriented edge-spread functions.

- **OMG-HH-0247** — Estimate nonnegative PSF from line-spread and point-source data.

- **OMG-HH-0248** — Separate lens blur from motion via repeated exposures.

- **OMG-HH-0249** — Store spatial/focus/focal/aperture interpolation with uncertainty.

- **OMG-HH-0250** — Reject calibration if holdout MTF prediction error exceeds declared tolerance.



### M026 — Optical deconvolution (P1) · OMG-HH-0251–0260

**Existing integration anchors:** [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py), [refinement.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/refinement.py), [AlphaRawDetail.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawDetail.java).

**Benefit and acceptance:** Target 2x MTF50 only in recoverably blurred regions; guard overshoot and noise. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0251** — Implement regularized Wiener restoration using measured OTF.

- **OMG-HH-0252** — Benchmark constrained Richardson-Lucy with noise-aware termination.

- **OMG-HH-0253** — Use separate radial and tangential blur kernels near corners.

- **OMG-HH-0254** — Bound inverse gain near OTF zeros.

- **OMG-HH-0255** — Adapt correction strength to local SNR and PSF uncertainty.

- **OMG-HH-0256** — Process highlight saturation as masked data.

- **OMG-HH-0257** — Avoid amplification of JPEG ringing by using linear RAW.

- **OMG-HH-0258** — Use overlap-add reconstruction halos around local PSF tiles.

- **OMG-HH-0259** — Test contrast and overshoot on physical edges and textures.

- **OMG-HH-0260** — Reject deconvolution where MTF improvement is not corroborated by chart resolution.



### M027 — Lens distortion correction (P1) · OMG-HH-0261–0270

**Existing integration anchors:** [optics.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optics.py), [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py).

**Benefit and acceptance:** Preserve reference geometry and reduce alignment error from lens projection. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0261** — Fit Brown-Conrady radial distortion over focal lengths.

- **OMG-HH-0262** — Fit tangential decentering coefficients from asymmetric chart residuals.

- **OMG-HH-0263** — Estimate uncertainty from held-out straight lines.

- **OMG-HH-0264** — Compose lens normalization with registration into one resampling step.

- **OMG-HH-0265** — Preserve original coordinate system for source provenance.

- **OMG-HH-0266** — Quantify retained image area after correction.

- **OMG-HH-0267** — Offer explicit crop and uncropped masked canvas outputs.

- **OMG-HH-0268** — Use interpolation kernels matched to reconstruction sampling model.

- **OMG-HH-0269** — Test lens profile mismatch and unsupported lens identifiers.

- **OMG-HH-0270** — Compare rectified architectural lines and edge MTF against predecessor.



### M028 — Chromatic aberration (P1) · OMG-HH-0271–0280

**Existing integration anchors:** [optics.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optics.py), [raw_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_advanced.py).

**Benefit and acceptance:** Halve color-edge displacement where calibrated; retain legitimate colored edges. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0271** — Measure red-green and blue-green lateral displacement across frame.

- **OMG-HH-0272** — Fit focal-length and aperture-dependent radial curves.

- **OMG-HH-0273** — Separate longitudinal color blur from lateral shifts.

- **OMG-HH-0274** — Apply channel mapping in raw observation geometry.

- **OMG-HH-0275** — Estimate local confidence from achromatic calibration features.

- **OMG-HH-0276** — Prevent color-channel clipping from biasing displacement fit.

- **OMG-HH-0277** — Use color PSF calibration for residual longitudinal blur.

- **OMG-HH-0278** — Protect intentional colored edges in fine artwork.

- **OMG-HH-0279** — Compare residual chroma RMS at center and corners.

- **OMG-HH-0280** — Reject models with worsening color registration on unseen charts.



### M029 — Lens shading and vignetting (P1) · OMG-HH-0281–0290

**Existing integration anchors:** [optics.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optics.py), [sensor.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/sensor.py).

**Benefit and acceptance:** Recover corner color and exposure without overstating detail or amplifying noise. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0281** — Capture uniform flat fields per lens aperture and focal length.

- **OMG-HH-0282** — Fit per-channel smooth shading model in sensor coordinates.

- **OMG-HH-0283** — Distinguish sensor PRNU from optical vignetting.

- **OMG-HH-0284** — Normalize correction at stable center reference.

- **OMG-HH-0285** — Propagate increased corner variance after gain correction.

- **OMG-HH-0286** — Cap gain using measured SNR rather than arbitrary brightness.

- **OMG-HH-0287** — Avoid flattening deliberate scene lighting gradients.

- **OMG-HH-0288** — Interpolate profiles only within calibrated range.

- **OMG-HH-0289** — Test under multiple focus distances and filters.

- **OMG-HH-0290** — Report corner noise versus uncorrected exposure before enabling.



### M030 — Focus breathing registration (P1) · OMG-HH-0291–0300

**Existing integration anchors:** [focus_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/focus_stack.py), [AlphaFocusGeometry.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusGeometry.java).

**Benefit and acceptance:** Reduce framing drift and local residuals between focused planes. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0291** — Measure apparent focal scaling across focus-distance steps.

- **OMG-HH-0292** — Fit breathing model separately for each lens.

- **OMG-HH-0293** — Use feature matches from overlapping sharp regions.

- **OMG-HH-0294** — Register blurred areas using low-frequency structure only.

- **OMG-HH-0295** — Correct radial differences beyond global scale if validated.

- **OMG-HH-0296** — Apply parallax masks for moving handheld camera worldpoints.

- **OMG-HH-0297** — Estimate uncertainty at large changes in focus.

- **OMG-HH-0298** — Hold reference perspective and output dimensions constant.

- **OMG-HH-0299** — Test near-to-far stacks against controlled chart positions.

- **OMG-HH-0300** — Report residual model failure before focus fusion.



### M031 — Handheld exposure strategy (P0) · OMG-HH-0301–0310

**Existing integration anchors:** [AutoIso.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AutoIso.java), [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java).

**Benefit and acceptance:** Reduce blur failures; evaluate sharp-frame yield rather than blanket ISO penalty. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0301** — Estimate safe shutter range from focal length and motion score.

- **OMG-HH-0302** — Use individual measured hand-shake distribution rather than fixed reciprocal rule.

- **OMG-HH-0303** — Select shorter exposures on moving people or vehicles.

- **OMG-HH-0304** — Prefer collecting more sharp frames to one long blurred frame.

- **OMG-HH-0305** — Protect highlights using RAW-aware clipping estimates when accessible.

- **OMG-HH-0306** — Use calibrated noise model to adjust acceptable ISO.

- **OMG-HH-0307** — Lock focus and aperture for matched static bursts.

- **OMG-HH-0308** — Offer a separate subject-motion profile for street shots.

- **OMG-HH-0309** — Never alter IBIS control outside documented/readback API.

- **OMG-HH-0310** — Compare blurred-frame rate and SNR against current auto settings.



### M032 — Shake detection and guidance (P0) · OMG-HH-0311–0320

**Existing integration anchors:** [AlphaPreviewMotion.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewMotion.java), [LiveAnalysis.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/LiveAnalysis.java).

**Benefit and acceptance:** Reduce motion-induced unusable exposures while preserving candid workflow. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0311** — Estimate angular image displacement from consecutive live-preview frames.

- **OMG-HH-0312** — Calibrate preview movement in native sensor pixels.

- **OMG-HH-0313** — Separate subject flow from global median background flow.

- **OMG-HH-0314** — Estimate predicted blur length from shutter and velocity.

- **OMG-HH-0315** — Display simple hold or shoot readiness indicator.

- **OMG-HH-0316** — Detect preview latency before using motion prediction.

- **OMG-HH-0317** — Compare signals with actual captured raw sharpness.

- **OMG-HH-0318** — Use optional available read-only IMU data only after verification.

- **OMG-HH-0319** — Predict short stable capture windows without delaying urgent shots.

- **OMG-HH-0320** — Disable guidance when confidence is insufficient.



### M033 — Directional motion deblur (P1) · OMG-HH-0321–0330

**Existing integration anchors:** [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py), [AlphaMotion.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaMotion.java).

**Benefit and acceptance:** Restore measurable contrast in mildly shaken images without manufacturing detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0321** — Estimate linear blur direction from multi-orientation edge responses.

- **OMG-HH-0322** — Estimate blur length using independent patch spectral attenuation.

- **OMG-HH-0323** — Use varying kernels where camera rotation changes blur across frame.

- **OMG-HH-0324** — Fit nonnegative motion kernels with calibrated uncertainty.

- **OMG-HH-0325** — Compare Wiener and regularized inverse filtering on known shakes.

- **OMG-HH-0326** — Combine sharper burst frames before attempting deconvolution.

- **OMG-HH-0327** — Mask saturated light trails from kernel estimation.

- **OMG-HH-0328** — Detect unstable inversion at missing frequency bands.

- **OMG-HH-0329** — Measure ringing near high-contrast text and neon signs.

- **OMG-HH-0330** — Fallback to unprocessed anchor when blur is too severe.



### M034 — Rolling distortion screening (P2) · OMG-HH-0331–0340

**Existing integration anchors:** [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py), [AlphaPreviewGeometry.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewGeometry.java).

**Benefit and acceptance:** Prevent row-dependent geometry from contaminating fusion; only correct if observed. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0331** — Measure row-dependent shifts on matched moving-camera charts.

- **OMG-HH-0332** — Fit smooth time-varying pose over image rows.

- **OMG-HH-0333** — Distinguish geometric distortion from perspective and lens distortion.

- **OMG-HH-0334** — Inspect capture mode metadata for verified readout behavior.

- **OMG-HH-0335** — Fit row warp on robust background correspondences.

- **OMG-HH-0336** — Constrain transform to prevent folding and stretching.

- **OMG-HH-0337** — Exclude moving foreground from readout estimation.

- **OMG-HH-0338** — Estimate residual uncertainty by row band.

- **OMG-HH-0339** — Compare global versus row-aware holdout alignment.

- **OMG-HH-0340** — Disable correction for unverified camera modes or negligible effect.



### M035 — Matched RAW noise stacking (P0) · OMG-HH-0341–0350

**Existing integration anchors:** [RawTools.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java), [noise.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/noise.py).

**Benefit and acceptance:** Target 2x SNR with four independent equal-quality samples; static regions only. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0341** — Implement per-pixel inverse-variance weighting in linear raw.

- **OMG-HH-0342** — Compute effective sample count from actual normalized weights.

- **OMG-HH-0343** — Clipped sample elimination before accumulation.

- **OMG-HH-0344** — Robustly trim transient outliers against calibrated predicted variance.

- **OMG-HH-0345** — Use reference-only fallback at motion boundaries.

- **OMG-HH-0346** — Address correlated noise through measured covariance.

- **OMG-HH-0347** — Accumulate in float64 or safe extended precision with known error.

- **OMG-HH-0348** — Retain individual variance estimates for fusion confidence.

- **OMG-HH-0349** — Compare empirical noise reduction against sqrt(N_eff).

- **OMG-HH-0350** — Verify texture preservation at matched exposure and final brightness.



### M036 — Patch-based denoising (P1) · OMG-HH-0351–0360

**Existing integration anchors:** [noise.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/noise.py), [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py).

**Benefit and acceptance:** Reduce random noise without smearing high-frequency texture. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0351** — Search similar patches only in valid spatial and color neighborhoods.

- **OMG-HH-0352** — Use noise-normalized patch distance with bias correction.

- **OMG-HH-0353** — Compare nonlocal means and transform-domain collaborative filters.

- **OMG-HH-0354** — Limit spatial reuse near strong edges and text.

- **OMG-HH-0355** — Use independent burst support to validate repeated structures.

- **OMG-HH-0356** — Set strength per phase and calibrated noise variance.

- **OMG-HH-0357** — Preserve isolated real highlights and stars.

- **OMG-HH-0358** — Suppress chroma noise independently of luminance detail.

- **OMG-HH-0359** — Measure repeatable texture contrast before and after denoise.

- **OMG-HH-0360** — Avoid applying multiple denoisers without end-to-end benefit test.



### M037 — Frequency-domain temporal denoise (P1) · OMG-HH-0361–0370

**Existing integration anchors:** [cfa_multiscale.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_multiscale.py), [noise.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/noise.py).

**Benefit and acceptance:** Exploit temporal redundancy while preventing ghosted high-frequency texture. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0361** — Partition frames into windowed overlap-add transform blocks.

- **OMG-HH-0362** — Estimate signal power from robust temporal statistics.

- **OMG-HH-0363** — Use 2D/3D Wiener shrinkage with calibrated noise power.

- **OMG-HH-0364** — Reduce temporal weight when correspondence confidence drops.

- **OMG-HH-0365** — Use phase-consistent transform input for raw lattices.

- **OMG-HH-0366** — Avoid temporal smoothing of moving subjects.

- **OMG-HH-0367** — Enforce unity DC response across frame overlap windows.

- **OMG-HH-0368** — Evaluate frequency-dependent noise power spectrum.

- **OMG-HH-0369** — Reject block seam or periodic artifact regression.

- **OMG-HH-0370** — Compare with matched RAW mean at identical input count.



### M038 — Banding and fixed-pattern noise (P1) · OMG-HH-0371–0380

**Existing integration anchors:** [sensor.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/sensor.py), [AlphaSensorCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSensorCalibration.java).

**Benefit and acceptance:** Halve measured row/column pattern amplitude where true sensor artifact exists. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0371** — Fit row offsets from dark calibration and available masked margins.

- **OMG-HH-0372** — Estimate column offsets robustly over flat captures.

- **OMG-HH-0373** — Separate gradients from fixed patterns using calibration not scene subtraction.

- **OMG-HH-0374** — Profile pattern changes by ISO and capture duration.

- **OMG-HH-0375** — Apply per-phase offsets before exposure normalization.

- **OMG-HH-0376** — Suppress periodic electronic interference only at identified calibration frequencies.

- **OMG-HH-0377** — Protect horizontal architectural and fabric patterns.

- **OMG-HH-0378** — Use independent frame averaging to isolate repeatable pattern.

- **OMG-HH-0379** — Measure row/column noise spectra on held-out darks.

- **OMG-HH-0380** — Reject subtractive corrections that remove real scene structure.



### M039 — Highlight-safe HDR capture (P1) · OMG-HH-0381–0390

**Existing integration anchors:** [AlphaBracket.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaBracket.java), [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java).

**Benefit and acceptance:** Increase recoverable scene range; never claim saturated detail recovered from no evidence. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0381** — Measure clipping risk separately per CFA channel.

- **OMG-HH-0382** — Choose equal-exposure highlight-safe burst for modest contrast.

- **OMG-HH-0383** — Add longer shadow exposure only if motion budget permits.

- **OMG-HH-0384** — Add short highlight frame when base clips.

- **OMG-HH-0385** — Use shutter bracketing with fixed aperture and focus.

- **OMG-HH-0386** — Validate actual shutter and ISO readback for each frame.

- **OMG-HH-0387** — Estimate useful exposure ratios from linear metadata and calibration.

- **OMG-HH-0388** — Prioritize anchor exposure for moving subject rendition.

- **OMG-HH-0389** — Terminate bracket when new exposures add negligible useful range.

- **OMG-HH-0390** — Measure retained step-wedge stops and blurred-frame rate.



### M040 — RAW HDR fusion (P1) · OMG-HH-0391–0400

**Existing integration anchors:** [AlphaRawPipeline.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawPipeline.java), [stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/stack.py).

**Benefit and acceptance:** Target +1 EV usable scene range (2x radiance range) without ghosts or color errors. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0391** — Convert samples to common linear exposure units.

- **OMG-HH-0392** — Model saturation and noise as censored observations.

- **OMG-HH-0393** — Weight long exposures for shadow SNR and short for highlights.

- **OMG-HH-0394** — Mask motion using exposure-invariant structure.

- **OMG-HH-0395** — Select single exposure for moving boundaries.

- **OMG-HH-0396** — Fuse near-clipping channels only with genuine other-exposure support.

- **OMG-HH-0397** — Validate response linearity and gain assumptions.

- **OMG-HH-0398** — Preserve floating-point HDR radiance until explicit output mapping.

- **OMG-HH-0399** — Detect halo risk at extreme brightness transitions.

- **OMG-HH-0400** — Measure step-wedge clipping shadow RMS and color error.



### M041 — Exposure fusion rendering (P1) · OMG-HH-0401–0410

**Existing integration anchors:** [stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/stack.py), [quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/quality.py).

**Benefit and acceptance:** Improve visible regional detail while preserving linear master and avoiding halos. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0401** — Separate HDR radiance estimation from display tone mapping.

- **OMG-HH-0402** — Use local exposure fusion masks derived from reliable source data.

- **OMG-HH-0403** — Preserve stable white balance across bracket frames.

- **OMG-HH-0404** — Anchor local contrast to reference scene gradients.

- **OMG-HH-0405** — Compress extreme highlights using monotonic shoulder curve.

- **OMG-HH-0406** — Protect shadow noise from excessive lift.

- **OMG-HH-0407** — Limit cross-boundary contrast compression.

- **OMG-HH-0408** — Expose user-adjustable global exposure and local strength in recipe.

- **OMG-HH-0409** — Compare chart step order and region contrast on same display transform.

- **OMG-HH-0410** — Export both linear master and tone-mapped derivative with metadata.



### M042 — Flash ambient blending (P2) · OMG-HH-0411–0420

**Existing integration anchors:** [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java), [CameraSession.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/CameraSession.java).

**Benefit and acceptance:** Retain sharp subjects and balanced ambient detail with verified flash workflow. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0411** — Capture ambient-only reference and optional flash reference.

- **OMG-HH-0412** — Record flash firing evidence and exposure settings.

- **OMG-HH-0413** — Estimate ambient/flash contribution on matched stationary regions.

- **OMG-HH-0414** — Detect motion between flash and ambient captures.

- **OMG-HH-0415** — Protect skin highlights from flash clipping.

- **OMG-HH-0416** — Normalize color separately for mixed flash and ambient illumination.

- **OMG-HH-0417** — Use local masks to preserve flash-frozen subject.

- **OMG-HH-0418** — Avoid treating moving shadow as geometric mismatch.

- **OMG-HH-0419** — Respect tested sync timing and recycle readiness.

- **OMG-HH-0420** — Compare subject sharpness, shadow noise and ghosting against single shot.



### M043 — Focus bracketing capture (P1) · OMG-HH-0421–0430

**Existing integration anchors:** [AlphaFocusStepCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusStepCalibration.java), [AlphaStackCapture.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java).

**Benefit and acceptance:** Automate valid focal-plane coverage only after verified lens control. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0421** — Measure focus command availability without writing undocumented controls.

- **OMG-HH-0422** — Calibrate repeatable step direction and actual focal-plane shift.

- **OMG-HH-0423** — Estimate focus range using selected near and far targets.

- **OMG-HH-0424** — Calculate step spacing from blur tolerance and depth of field.

- **OMG-HH-0425** — Account for focus hysteresis with consistent approach direction.

- **OMG-HH-0426** — Set fixed exposure and aperture before bracket.

- **OMG-HH-0427** — Read back focus position if supported and mark unknown otherwise.

- **OMG-HH-0428** — Detect failed or stalled focus step from image evidence.

- **OMG-HH-0429** — Capture redundant near/far frames where coverage is uncertain.

- **OMG-HH-0430** — Fallback to guided manual focus sequence when API not supported.



### M044 — Focus map estimation (P1) · OMG-HH-0431–0440

**Existing integration anchors:** [focus_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/focus_stack.py), [AlphaFocusAssist.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusAssist.java).

**Benefit and acceptance:** Identify truly sharp plane per region instead of choosing noisy or contrasty blur. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0431** — Compute multi-scale Laplacian energy normalized by noise.

- **OMG-HH-0432** — Measure local edge-spread width as secondary confidence.

- **OMG-HH-0433** — Account for exposure mismatch in focus scores.

- **OMG-HH-0434** — Detect flat regions with unidentifiable best focus.

- **OMG-HH-0435** — Estimate winner margin across neighboring focal planes.

- **OMG-HH-0436** — Apply edge-aware spatial coherence with depth discontinuities preserved.

- **OMG-HH-0437** — Reject maps driven by specular or saturated pixels.

- **OMG-HH-0438** — Avoid foreground bokeh spill into background label.

- **OMG-HH-0439** — Produce depth-order and confidence overlays.

- **OMG-HH-0440** — Validate labeled focal planes using stepped targets.



### M045 — Focus fusion compositing (P1) · OMG-HH-0441–0450

**Existing integration anchors:** [focus_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/focus_stack.py), [quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/quality.py).

**Benefit and acceptance:** Target 2x in-focus depth range with clean boundaries on static subjects. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0441** — Align focus frames using breathing-aware shared registration.

- **OMG-HH-0442** — Use confidence-weighted sharpness masks for source selection.

- **OMG-HH-0443** — Combine low-frequency tone with sharpest supported high-frequency detail.

- **OMG-HH-0444** — Preserve occluded background as missing evidence.

- **OMG-HH-0445** — Use depth-consistent seam placement.

- **OMG-HH-0446** — Detect nearby subject motion between focal planes.

- **OMG-HH-0447** — Blend boundaries only where both source observations agree.

- **OMG-HH-0448** — Protect reference highlights and fine hair from halo seams.

- **OMG-HH-0449** — Keep focus source index per pixel.

- **OMG-HH-0450** — Compare in-focus depth coverage and image fidelity to best single frame.



### M046 — Joint focus HDR and SR (P2) · OMG-HH-0451–0460

**Existing integration anchors:** [quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/quality.py), [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py).

**Benefit and acceptance:** Combine modes without multiplying unreliable inputs; preserve source provenance. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0451** — Group frames by measured exposure and focal plane.

- **OMG-HH-0452** — Independently align each compatible group to one anchor.

- **OMG-HH-0453** — Recover noise/detail within each matched focus/exposure group.

- **OMG-HH-0454** — Fuse exposure layers before final focal-plane compositing when valid.

- **OMG-HH-0455** — Compare alternate processing order in holdout tests.

- **OMG-HH-0456** — Estimate cumulative interpolation uncertainty across stages.

- **OMG-HH-0457** — Avoid combining near and far planes into single optical PSF.

- **OMG-HH-0458** — Flag time-induced movement across bracket groups.

- **OMG-HH-0459** — Allocate frame count using expected quality benefit per group.

- **OMG-HH-0460** — Require ablation showing added mode improves no-regression metrics.



### M047 — AF accuracy validation (P0) · OMG-HH-0461–0470

**Existing integration anchors:** [AlphaAfRequest.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaAfRequest.java), [AlphaFocus.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocus.java).

**Benefit and acceptance:** Reduce missed-focus rate and prove runtime compatibility before auto commands. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0461** — Measure focus repeatability on near/mid/far subject charts.

- **OMG-HH-0462** — Validate autofocus callback generation against current session.

- **OMG-HH-0463** — Compare reported AF lock to captured raw edge metric.

- **OMG-HH-0464** — Calibrate selected ROI focus metric against actual plane error.

- **OMG-HH-0465** — Detect stale callbacks and autofocus timeout.

- **OMG-HH-0466** — Retry only when focus improvement is probable and time permits.

- **OMG-HH-0467** — Measure focus performance across aperture and low light.

- **OMG-HH-0468** — Record AF failure reason and preserve manual operation.

- **OMG-HH-0469** — Test supported lenses and firmware 4.01 separately.

- **OMG-HH-0470** — Verify no regression in shutter responsiveness or focus state restoration.



### M048 — Eye-focused portrait capture (P1) · OMG-HH-0471–0480

**Existing integration anchors:** [AlphaEyeTarget.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaEyeTarget.java), [AlphaPortraitState.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPortraitState.java).

**Benefit and acceptance:** Improve eye-in-focus keeper rate; no claim of newer native AF replacement. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0471** — Evaluate existing eye-position hint on labeled portraits.

- **OMG-HH-0472** — Detect face boxes using resource-bounded offline model if licensed.

- **OMG-HH-0473** — Find eye landmarks only when confidence meets calibrated threshold.

- **OMG-HH-0474** — Choose near eye or explicitly selected eye from user preference.

- **OMG-HH-0475** — Map preview coordinates into active sensor focus area.

- **OMG-HH-0476** — Track selected face continuity across half presses.

- **OMG-HH-0477** — Reject closed-eye frames using validated landmark evidence.

- **OMG-HH-0478** — Score eye-region focus from actual RAW after capture.

- **OMG-HH-0479** — Fall back to face box or manual ROI on failed eye detection.

- **OMG-HH-0480** — Measure keeper rate across glasses lighting and subject angles.



### M049 — Subject tracking (P2) · OMG-HH-0481–0490

**Existing integration anchors:** [AlphaSubject.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSubject.java), [AlphaPreviewMotion.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewMotion.java).

**Benefit and acceptance:** Keep selected subject ROI stable when photographer moves. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0481** — Initialize user-selected bounded tracking window.

- **OMG-HH-0482** — Track ROI via correlation or sparse features across preview frames.

- **OMG-HH-0483** — Estimate velocity and prediction uncertainty from timestamps.

- **OMG-HH-0484** — Detect loss through appearance and motion consistency.

- **OMG-HH-0485** — Reacquire only with identity confidence rather than nearest object.

- **OMG-HH-0486** — Protect against switching between adjacent faces or vehicles.

- **OMG-HH-0487** — Distinguish image-space subject tracking from autofocus performance.

- **OMG-HH-0488** — Keep update rate within measured preview CPU budget.

- **OMG-HH-0489** — Expose manual override and tracking-off state.

- **OMG-HH-0490** — Validate successful ROI persistence and tracking failure rate.



### M050 — Manual focus assistance (P1) · OMG-HH-0491–0500

**Existing integration anchors:** [AlphaFocusAssist.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusAssist.java), [OverlayView.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/OverlayView.java).

**Benefit and acceptance:** Help achieve higher measured focus quality without algorithmic fake detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0491** — Create noise-adaptive focus-peaking thresholds.

- **OMG-HH-0492** — Show peaking only for edges above calibrated focus metric.

- **OMG-HH-0493** — Add centered magnifier with exact sensor coordinate mapping.

- **OMG-HH-0494** — Support selected off-center ROI magnification.

- **OMG-HH-0495** — Display focus trend over small manual focus adjustments.

- **OMG-HH-0496** — Use separate near/far sharpness indicators from selected patches.

- **OMG-HH-0497** — Avoid false peaking on sensor noise and clipped lights.

- **OMG-HH-0498** — Compare loupe image with unscaled RAW crop where available.

- **OMG-HH-0499** — Warn when movement invalidates focus trend.

- **OMG-HH-0500** — Measure focus success in blinded manual shooting trial.



### M051 — Aperture selection (P1) · OMG-HH-0501–0510

**Existing integration anchors:** [AlphaHyperfocal.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaHyperfocal.java), [AlphaLensCalibration.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaLensCalibration.java).

**Benefit and acceptance:** Select aperture balancing diffraction aberrations and depth for actual lenses. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0501** — Use measured MTF profiles rather than generic sweet-spot constants.

- **OMG-HH-0502** — Estimate subject distance and desired depth band if available.

- **OMG-HH-0503** — Compute depth-of-field from explicit acceptable blur diameter.

- **OMG-HH-0504** — Penalize diffraction at narrow aperture based on measured response.

- **OMG-HH-0505** — Compare central and corner sharpness for architectural subjects.

- **OMG-HH-0506** — Account for shutter/ISO change required by stopping down.

- **OMG-HH-0507** — Recommend wide aperture when motion dominates lens blur.

- **OMG-HH-0508** — Recommend focus stack instead of excessive stopping down when static.

- **OMG-HH-0509** — Display rationale and confidence without forcing aperture change.

- **OMG-HH-0510** — Validate chosen settings against best chart-derived alternatives.



### M052 — Handheld night mode (P0) · OMG-HH-0511–0520

**Existing integration anchors:** [AlphaStackCapture.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java), [noise.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/noise.py).

**Benefit and acceptance:** Target 2x SNR plus reduced motion blur on static night detail where supported. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0511** — Capture highlight-protected short anchor for neon signage.

- **OMG-HH-0512** — Estimate static versus moving regions from preview and burst.

- **OMG-HH-0513** — Select adaptive frame count based on effective static support.

- **OMG-HH-0514** — Use ISO-aware weighting for deep shadows.

- **OMG-HH-0515** — Reject frames with moving headlights contaminating background.

- **OMG-HH-0516** — Use per-region fallback when people enter scene.

- **OMG-HH-0517** — Preserve dark scene atmosphere in rendered derivative.

- **OMG-HH-0518** — Quantify color stability in mixed LED and tungsten lighting.

- **OMG-HH-0519** — Avoid long exposures that exceed shake-safe duration.

- **OMG-HH-0520** — Compare against single best RAW and current mean on street-night holdouts.



### M053 — Low-light color fidelity (P1) · OMG-HH-0521–0530

**Existing integration anchors:** [raw_quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_quality.py), [raw_wave2.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_wave2.py).

**Benefit and acceptance:** Improve chroma SNR and color stability without gray-smearing texture. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0521** — Estimate illuminant from stable unclipped neutral regions.

- **OMG-HH-0522** — Apply variance-aware chroma denoising in linear color space.

- **OMG-HH-0523** — Use separate red/blue variance for weak channel observations.

- **OMG-HH-0524** — Protect small colored lights from outlier removal.

- **OMG-HH-0525** — Reject inconsistent white balance within matched burst.

- **OMG-HH-0526** — Recover color from high-SNR auxiliary frame only where registered.

- **OMG-HH-0527** — Measure chroma error with low-light chart reference.

- **OMG-HH-0528** — Maintain neutral shadow black and avoid tint drift.

- **OMG-HH-0529** — Constrain saturation boost to reliable recovered chroma.

- **OMG-HH-0530** — Preserve unadjusted linear master as output option.



### M054 — Street action mode (P0) · OMG-HH-0531–0540

**Existing integration anchors:** [AlphaShutterGate.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaShutterGate.java), [AlphaSubject.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSubject.java).

**Benefit and acceptance:** Improve sharp-action keeper count without fabricating moving subject detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0531** — Use short exposure for detected motion and user intent.

- **OMG-HH-0532** — Keep first usable anchor even before optional burst completes.

- **OMG-HH-0533** — Score subject sharpness independently from background.

- **OMG-HH-0534** — Suppress cross-frame merge on moving people and vehicles.

- **OMG-HH-0535** — Recover static architecture around action using local masks.

- **OMG-HH-0536** — Select action timestamp explicitly rather than automatic blend of poses.

- **OMG-HH-0537** — Prevent burst sequencing from delaying shutter release excessively.

- **OMG-HH-0538** — Record capture lag distribution under device load.

- **OMG-HH-0539** — Test candid sequences with crossing and occlusion.

- **OMG-HH-0540** — Offer single-frame fast fallback at low resource budget.



### M055 — Architecture ultra-resolution (P1) · OMG-HH-0541–0550

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [omega_pipeline.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_pipeline.py).

**Benefit and acceptance:** Maximize genuine façade detail in handheld static buildings. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0541** — Select sharp base exposure with representative framing.

- **OMG-HH-0542** — Guide freehand offsets to obtain useful phase diversity.

- **OMG-HH-0543** — Use plane-aware projective registration for façade.

- **OMG-HH-0544** — Protect foreground pedestrians and foliage with motion masks.

- **OMG-HH-0545** — Handle fine repeated windows with ambiguity checks.

- **OMG-HH-0546** — Measure façade detail transfer in multiple orientations.

- **OMG-HH-0547** — Preserve straight architectural edges without unwanted stretch.

- **OMG-HH-0548** — Use localized 48/96 MP reconstruction only when supported.

- **OMG-HH-0549** — Report partial coverage of additional resolution.

- **OMG-HH-0550** — Compare with original RAW at fixed scene scale and equal final dimensions.



### M056 — Landscape detail mode (P1) · OMG-HH-0551–0560

**Existing integration anchors:** [cfa_multiscale.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_multiscale.py), [guarded_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/guarded_stack.py).

**Benefit and acceptance:** Improve distant detail while protecting wind/cloud/water motion. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0551** — Select depth-aware anchor for foreground and horizon.

- **OMG-HH-0552** — Identify moving foliage from temporal residuals.

- **OMG-HH-0553** — Freeze or reference moving cloud regions as selected.

- **OMG-HH-0554** — Separate atmospheric shimmer from sensor motion.

- **OMG-HH-0555** — Fuse stable rock and building patches with strong support.

- **OMG-HH-0556** — Avoid amplifying haze as false texture.

- **OMG-HH-0557** — Correct uneven regional exposure without clipping sky.

- **OMG-HH-0558** — Measure texture transfer on branches and distant terrain.

- **OMG-HH-0559** — Keep horizon geometry aligned to anchor.

- **OMG-HH-0560** — Validate separate static and dynamic region metrics.



### M057 — Portrait detail mode (P1) · OMG-HH-0561–0570

**Existing integration anchors:** [AlphaEyeTarget.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaEyeTarget.java), [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py).

**Benefit and acceptance:** Preserve natural skin and crisp eyes with subject-safe handheld fusion. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0561** — Select eye-sharp reference frame before denoising.

- **OMG-HH-0562** — Track facial landmarks only to define reliable region correspondence.

- **OMG-HH-0563** — Avoid cross-frame pose morphing or identity changes.

- **OMG-HH-0564** — Protect hair and eyelashes with fine boundary masks.

- **OMG-HH-0565** — Align static facial regions only under low motion uncertainty.

- **OMG-HH-0566** — Denoise smooth skin using calibrated noise not beauty smoothing.

- **OMG-HH-0567** — Retain natural pores via texture contrast verification.

- **OMG-HH-0568** — Preserve bokeh from anchor to avoid double edges.

- **OMG-HH-0569** — Use separate regional layer strengths for subject/background.

- **OMG-HH-0570** — Compare eye MTF proxy and skin texture against best original.



### M058 — Macro detail mode (P2) · OMG-HH-0571–0580

**Existing integration anchors:** [focus_stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/focus_stack.py), [AlphaFocusGeometry.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaFocusGeometry.java).

**Benefit and acceptance:** Increase usable close-up focus coverage while coping with severe parallax. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0571** — Estimate macro image-scale and movement sensitivity.

- **OMG-HH-0572** — Guide small focus changes with overlap of sharp focal zones.

- **OMG-HH-0573** — Use local feature correspondence around sharp patches.

- **OMG-HH-0574** — Detect depth-dependent magnification between focus planes.

- **OMG-HH-0575** — Exclude changing flower or insect poses from fusion.

- **OMG-HH-0576** — Keep tiny texture details without halo at depth discontinuity.

- **OMG-HH-0577** — Adapt shot count to subject stability.

- **OMG-HH-0578** — Use reference before reconstructing magnification differences.

- **OMG-HH-0579** — Measure focus coverage on stepped macro targets.

- **OMG-HH-0580** — Reject unsupported stack if geometry confidence is weak.



### M059 — Astrophotography mode (P2) · OMG-HH-0581–0590

**Existing integration anchors:** [AlphaStackCapture.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java), [sensor.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/sensor.py).

**Benefit and acceptance:** Reduce night-sky noise when usable short exposures exist; no tripod assumed. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0581** — Use short exposure based on observed star elongation and motion.

- **OMG-HH-0582** — Detect stars from repeatable above-noise point sources.

- **OMG-HH-0583** — Align sky separately from ground using robust feature matching.

- **OMG-HH-0584** — Mask moving clouds and terrestrial foreground.

- **OMG-HH-0585** — Estimate sky rotation for sequences spanning longer intervals.

- **OMG-HH-0586** — Calibrate hot pixels using matched dark captures.

- **OMG-HH-0587** — Protect valid isolated star points from impulse filter.

- **OMG-HH-0588** — Merge linear star signal with variance weights.

- **OMG-HH-0589** — Measure limiting signal/noise and point spread width.

- **OMG-HH-0590** — Disable stacking when too few sharp star frames exist.



### M060 — Long-exposure simulation (P2) · OMG-HH-0591–0600

**Existing integration anchors:** [stack.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/stack.py), [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java).

**Benefit and acceptance:** Produce intentional time-integrated effects separately from resolution claims. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0591** — Capture sequence of short individually sharp exposures.

- **OMG-HH-0592** — Register stationary background against anchor.

- **OMG-HH-0593** — Estimate temporal sampling gaps from actual timestamps.

- **OMG-HH-0594** — Integrate moving water or light trails in explicit creative mode.

- **OMG-HH-0595** — Use clipped-sample aware accumulation.

- **OMG-HH-0596** — Preserve steady scene exposure normalization.

- **OMG-HH-0597** — Allow selecting valid sequence start and end frames.

- **OMG-HH-0598** — Expose moving-region artistic mask without confusing with deghosting.

- **OMG-HH-0599** — Maintain separate original and composite assets.

- **OMG-HH-0600** — Label time-stack output as creative integration not higher optical resolution.



### M061 — Multi-frame panorama graph (P1) · OMG-HH-0601–0610

**Existing integration anchors:** [omega_pano.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_pano.py), [handheld_overlay.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/handheld_overlay.py).

**Benefit and acceptance:** Build wider high-resolution scene from real additional coverage, not upsampling. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0601** — Discover pairwise overlap graph between shots.

- **OMG-HH-0602** — Estimate transforms for adjacent and nonadjacent frames.

- **OMG-HH-0603** — Choose reference pose for intentional panorama viewpoint.

- **OMG-HH-0604** — Run global robust bundle adjustment over matched features.

- **OMG-HH-0605** — Detect loop closure inconsistency in wide sweeps.

- **OMG-HH-0606** — Reject disconnected or weakly constrained frames.

- **OMG-HH-0607** — Normalize lens distortion before projection.

- **OMG-HH-0608** — Allocate canvas from actual union coverage.

- **OMG-HH-0609** — Retain valid-pixel footprint and optional crop.

- **OMG-HH-0610** — Report output count separately from local angular resolution.



### M062 — Panorama parallax seam selection (P1) · OMG-HH-0611–0620

**Existing integration anchors:** [geometry_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/geometry_advanced.py), [omega_pano.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_pano.py).

**Benefit and acceptance:** Avoid double edges and preserve static details in freehand sweeps. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0611** — Compute disagreement costs from geometry and brightness.

- **OMG-HH-0612** — Use seam path avoiding strong structural features.

- **OMG-HH-0613** — Detect moving people crossing overlap seams.

- **OMG-HH-0614** — Partition near and far planes before seam optimization.

- **OMG-HH-0615** — Use optimal seam rather than averaging incompatible structures.

- **OMG-HH-0616** — Propagate source ownership across panorama layers.

- **OMG-HH-0617** — Use multiband blending only where geometry agrees.

- **OMG-HH-0618** — Protect long straight lines from crossing seams.

- **OMG-HH-0619** — Quantify seam discontinuity and duplicate features.

- **OMG-HH-0620** — Allow manual seam correction with non-destructive recipe.



### M063 — Panorama projection and scale (P1) · OMG-HH-0621–0630

**Existing integration anchors:** [omega_pano.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_pano.py), [optics.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optics.py).

**Benefit and acceptance:** Keep useful detail across wide field of view with explicit projection geometry. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0621** — Support planar projection for moderate flat scenes.

- **OMG-HH-0622** — Use cylindrical projection for broad horizontal sweeps.

- **OMG-HH-0623** — Use spherical projection for multi-row sweeps.

- **OMG-HH-0624** — Calibrate focal pixels from verified lens metadata.

- **OMG-HH-0625** — Estimate horizon with robust straight-line geometry.

- **OMG-HH-0626** — Calculate local sampling density after projection.

- **OMG-HH-0627** — Avoid over-enlarging weakly sampled panorama ends.

- **OMG-HH-0628** — Use one high-quality resampling step across projection and alignment.

- **OMG-HH-0629** — Expose orientation and optional crop explicitly.

- **OMG-HH-0630** — Test known-grid panorama distortion and MTF across projection field.



### M064 — Multi-row mosaic capture (P2) · OMG-HH-0631–0640

**Existing integration anchors:** [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java), [OverlayView.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/OverlayView.java).

**Benefit and acceptance:** Capture genuine multi-position detail at high angular resolution from hand-held shots. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0631** — Provide thumbnail overlap guide based on previous accepted capture.

- **OMG-HH-0632** — Plan grid or serpentine capture without requiring exact position.

- **OMG-HH-0633** — Track coverage progress against target reference angular field.

- **OMG-HH-0634** — Recommend overlap from measured matching success.

- **OMG-HH-0635** — Detect missing scene cells and suggest retake.

- **OMG-HH-0636** — Lock exposure white balance and focal length when practical.

- **OMG-HH-0637** — Record camera orientation only if available safely.

- **OMG-HH-0638** — Preview coarse mosaic without altering original files.

- **OMG-HH-0639** — Warn about close foreground parallax.

- **OMG-HH-0640** — Measure completion rate and real retained pixel coverage.



### M065 — Image layer project schema (P1) · OMG-HH-0641–0650

**Existing integration anchors:** [AlphaRecipeStore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRecipeStore.java), [omega_studio.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_studio.py).

**Benefit and acceptance:** Enable editable layered photographs while preserving sources and processing order. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0641** — Define versioned graph of source RAW and derivative nodes.

- **OMG-HH-0642** — Store ordered adjustment layers with parameter bounds.

- **OMG-HH-0643** — Store per-layer blend modes and opacity in linear-light semantics.

- **OMG-HH-0644** — Reference all source files by immutable hash.

- **OMG-HH-0645** — Attach registration and calibration identifiers to raster layers.

- **OMG-HH-0646** — Persist masks with coordinate reference and resolution.

- **OMG-HH-0647** — Validate project schema against unknown fields and cyclic dependencies.

- **OMG-HH-0648** — Provide explicit reference image layer as immutable base.

- **OMG-HH-0649** — Support named layer groups for focus HDR or resolution.

- **OMG-HH-0650** — Round-trip sanctioned project files without changing source pixels.



### M066 — Layer mask engine (P1) · OMG-HH-0651–0660

**Existing integration anchors:** [AlphaGeometryRows.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaGeometryRows.java), [omega_studio.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_studio.py).

**Benefit and acceptance:** Allow selective restoration without degrading reliable regions. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0651** — Represent masks as bounded grayscale coverage maps.

- **OMG-HH-0652** — Generate masks from registration confidence and source validity.

- **OMG-HH-0653** — Support gradient masks anchored in reference image coordinates.

- **OMG-HH-0654** — Generate luminance range masks in linear exposure units.

- **OMG-HH-0655** — Generate color range masks with calibrated color transforms.

- **OMG-HH-0656** — Allow ROI brush mask with reversible stroke storage.

- **OMG-HH-0657** — Feather boundaries according to measured alignment uncertainty.

- **OMG-HH-0658** — Intersect motion masks and occlusion exclusions before merge.

- **OMG-HH-0659** — Preview actual affected area at native crop resolution.

- **OMG-HH-0660** — Verify mask edges do not leak unsupported detail.



### M067 — Layer compositing math (P1) · OMG-HH-0661–0670

**Existing integration anchors:** [AlphaRgbRows.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRgbRows.java), [precision_raw.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/precision_raw.py).

**Benefit and acceptance:** Composite in physically meaningful precision; avoid extra resampling and clipping. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0661** — Implement alpha compositing in linear RGB not gamma-encoded values.

- **OMG-HH-0662** — Separate additive exposure accumulation from artistic opacity blends.

- **OMG-HH-0663** — Use premultiplied alpha with explicit zero-coverage handling.

- **OMG-HH-0664** — Perform precision-safe multiply/screen only on creative derivatives.

- **OMG-HH-0665** — Restrict detail blend to frequency bands with source evidence.

- **OMG-HH-0666** — Apply clipping only at explicit output conversion.

- **OMG-HH-0667** — Compose homographies into a single sample operation.

- **OMG-HH-0668** — Propagate variance and support through composite math.

- **OMG-HH-0669** — Test analytic blends and overflow at 16-bit boundaries.

- **OMG-HH-0670** — Retain per-source contribution when fusing scientific layers.



### M068 — Layer adjustment tools (P1) · OMG-HH-0671–0680

**Existing integration anchors:** [AlphaRecipeStore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRecipeStore.java), [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py).

**Benefit and acceptance:** Enable local image-quality correction without irreversible global changes. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0671** — Add exposure adjustment layer with linear EV multiplier.

- **OMG-HH-0672** — Add calibrated white balance layer with channel gains.

- **OMG-HH-0673** — Add local contrast layer constrained against halo threshold.

- **OMG-HH-0674** — Add conditional denoise layer with calibrated variance parameters.

- **OMG-HH-0675** — Add PSF restoration layer bound to measured optical profile.

- **OMG-HH-0676** — Add focus-source layer representing actual sharp focal plane.

- **OMG-HH-0677** — Add HDR-source layer with saturation and motion support.

- **OMG-HH-0678** — Add geometry layer that composes transforms without repeated resampling.

- **OMG-HH-0679** — Add color grading layer explicitly separate from scientific master.

- **OMG-HH-0680** — Add status indicator when edit is creative rather than evidence restoration.



### M069 — Layer history and rendering (P1) · OMG-HH-0681–0690

**Existing integration anchors:** [AlphaSafeWrite.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSafeWrite.java), [omega_studio.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_studio.py).

**Benefit and acceptance:** No unsupported overwrite; preview and export remain reproducible. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0681** — Record immutable versioned adjustment operations.

- **OMG-HH-0682** — Implement undo and redo on graph state rather than recompressing pixels.

- **OMG-HH-0683** — Use cached previews keyed by source mask and parameter hashes.

- **OMG-HH-0684** — Invalidate downstream nodes when upstream layer changes.

- **OMG-HH-0685** — Render full-res on demand from original linear inputs.

- **OMG-HH-0686** — Compare preview with corresponding final image scaled identically.

- **OMG-HH-0687** — Allow alternative variants sharing original content hashes.

- **OMG-HH-0688** — Save project atomically with previous-project recoverability.

- **OMG-HH-0689** — Implement before-after and individual layer visibility toggles.

- **OMG-HH-0690** — Verify flattened export maps to exact recorded layer graph.



### M070 — Color calibration (P1) · OMG-HH-0691–0700

**Existing integration anchors:** [raw_wave2.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_wave2.py), [precision_raw.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/precision_raw.py).

**Benefit and acceptance:** Reduce objective color error on calibrated targets without compromising detail. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0691** — Capture neutral and color chart under known daylight illuminant.

- **OMG-HH-0692** — Repeat under tungsten and representative LED sources.

- **OMG-HH-0693** — Fit camera-to-working-space matrix on training swatches.

- **OMG-HH-0694** — Validate independent swatches with CIEDE2000 error.

- **OMG-HH-0695** — Fit dual-illuminant interpolation and confidence range.

- **OMG-HH-0696** — Preserve neutral-axis behavior across exposure levels.

- **OMG-HH-0697** — Guard against negative-color clipping in wide gamut.

- **OMG-HH-0698** — Avoid profile fitting from processed JPEG values.

- **OMG-HH-0699** — Record chart reference and illuminant metadata.

- **OMG-HH-0700** — Compare color accuracy and texture transfer against prior default.



### M071 — White balance consistency (P1) · OMG-HH-0701–0710

**Existing integration anchors:** [AlphaRecipeStore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRecipeStore.java), [raw_quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_quality.py).

**Benefit and acceptance:** Halve burst-to-burst neutral drift where measurable. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0701** — Extract verified per-frame raw white balance metadata.

- **OMG-HH-0702** — Lock rendering gains across matched burst.

- **OMG-HH-0703** — Estimate neutral gains from selected unclipped ROI.

- **OMG-HH-0704** — Exclude saturated and low-SNR shadow samples.

- **OMG-HH-0705** — Separate camera white balance metadata from physical illuminant estimate.

- **OMG-HH-0706** — Support fixed Kelvin/tint conversion through calibrated profile.

- **OMG-HH-0707** — Estimate mixed-illuminant region weights only with high confidence.

- **OMG-HH-0708** — Keep independent flash and ambient transforms in separate layers.

- **OMG-HH-0709** — Provide neutral gray before-after check.

- **OMG-HH-0710** — Validate color drift under flicker and changing light.



### M072 — Highlight reconstruction (P1) · OMG-HH-0711–0720

**Existing integration anchors:** [raw_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_advanced.py), [precision_raw.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/precision_raw.py).

**Benefit and acceptance:** Recover only information supported by unclipped measurements. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0711** — Track per-CFA-phase clipping map before demosaic.

- **OMG-HH-0712** — Use unclipped alternative frame when registered and exposure calibrated.

- **OMG-HH-0713** — Use nonclipped channels for conservative luminance estimate when justified.

- **OMG-HH-0714** — Flag color reconstruction without full channel evidence.

- **OMG-HH-0715** — Avoid synthesizing sharp detail in saturated areas.

- **OMG-HH-0716** — Distinguish specular highlight from clipped diffuse surface.

- **OMG-HH-0717** — Estimate transition to clipping without discontinuous hue.

- **OMG-HH-0718** — Protect neon text and bright windows with local source selection.

- **OMG-HH-0719** — Export highlight support map and clipped-region count.

- **OMG-HH-0720** — Compare reconstructed chart features against short-exposure truth.



### M073 — Tone and local contrast (P1) · OMG-HH-0721–0730

**Existing integration anchors:** [detail.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/detail.py), [editorial.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/editorial.py).

**Benefit and acceptance:** Make recovered detail visible while preserving fidelity and separate master. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0721** — Operate on monotonic scene-referred luminance before display mapping.

- **OMG-HH-0722** — Use edge-aware local contrast to avoid large halos.

- **OMG-HH-0723** — Preserve local gradient ordering in highlight shoulder.

- **OMG-HH-0724** — Limit shadow contrast when SNR is low.

- **OMG-HH-0725** — Avoid excessive black crush through explicit tonal clipping stats.

- **OMG-HH-0726** — Use calibrated contrast curves for neutral and print rendering.

- **OMG-HH-0727** — Offer user control separate from physical recovery.

- **OMG-HH-0728** — Evaluate local edge overshoot after rendering.

- **OMG-HH-0729** — Check shadow texture visibility at equal displayed luminance.

- **OMG-HH-0730** — Keep linear scene master unchanged for reversible editing.



### M074 — Anti-alias and moire controls (P1) · OMG-HH-0731–0740

**Existing integration anchors:** [raw_advanced.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_advanced.py), [raw_quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/raw_quality.py).

**Benefit and acceptance:** Reduce false-color and repeated-pattern artifacts without hiding resolved texture. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0731** — Detect alternating chroma energy in fine repeating structures.

- **OMG-HH-0732** — Estimate alias ambiguity from subpixel sample diversity.

- **OMG-HH-0733** — Treat monochrome and colored periodic patterns separately.

- **OMG-HH-0734** — Use multi-frame evidence to distinguish true high frequency from alias.

- **OMG-HH-0735** — Apply directional chroma filtering only where alias confidence is high.

- **OMG-HH-0736** — Preserve luma contrast when suppressing unsupported color.

- **OMG-HH-0737** — Avoid frequency notch on valid scene pattern.

- **OMG-HH-0738** — Create zone plate and Siemens-star stress scenes.

- **OMG-HH-0739** — Measure false-chroma RMS and pattern fidelity simultaneously.

- **OMG-HH-0740** — Provide native fallback when alias ambiguity is unresolved.



### M075 — High-precision RAW processing (P0) · OMG-HH-0741–0750

**Existing integration anchors:** [precision_raw.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/precision_raw.py), [AlphaCfaRows.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCfaRows.java).

**Benefit and acceptance:** Protect measurable dynamic range and detail from numeric loss. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0741** — Use floating linear intermediate before tone curve.

- **OMG-HH-0742** — Preserve original black-corrected counts with documented units.

- **OMG-HH-0743** — Avoid early rounding in multi-frame normalization.

- **OMG-HH-0744** — Use compensated sums for long weighted bursts.

- **OMG-HH-0745** — Check integer accumulators for overflow at maximum supported frame count.

- **OMG-HH-0746** — Track clipping before any output encoding.

- **OMG-HH-0747** — Verify signed residual operations on low-signal shadows.

- **OMG-HH-0748** — Measure quantization error after each format conversion.

- **OMG-HH-0749** — Retain per-channel exposure scale in provenance.

- **OMG-HH-0750** — Validate extreme signal and tiny gradient fixtures using independent reference arithmetic.



### M076 — DNG and TIFF master outputs (P1) · OMG-HH-0751–0760

**Existing integration anchors:** [RawTools.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java), [TiffOut.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/TiffOut.java).

**Benefit and acceptance:** Preserve linear samples and metadata; never mislabel computational derivative as native RAW. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0751** — Separate original ARW from reconstructed image assets.

- **OMG-HH-0752** — For mosaiced derivative encode correct CFA layout and black/white metadata.

- **OMG-HH-0753** — For demosaiced derivative use linear DNG only when fully standards-compatible.

- **OMG-HH-0754** — Export lossless 16-bit TIFF with working color profile.

- **OMG-HH-0755** — Use floating TIFF for HDR radiance beyond integer normalized ceiling when supported.

- **OMG-HH-0756** — Validate row order and orientation against reference.

- **OMG-HH-0757** — Write source-hash provenance alongside export.

- **OMG-HH-0758** — Open exported output in independent readers and compare samples.

- **OMG-HH-0759** — Avoid claiming 14-bit capture became true 16-bit sensor measurement.

- **OMG-HH-0760** — Keep reference output and fallback on export validation failure.



### M077 — Media asset grouping (P1) · OMG-HH-0761–0770

**Existing integration anchors:** [AlphaMediaIndex.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaMediaIndex.java), [AlphaStackCapture.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java).

**Benefit and acceptance:** Prevent mixed-session source errors and simplify burst review. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0761** — Assign session UUID to each capture plan.

- **OMG-HH-0762** — Group exposures by compatible settings and scene continuity.

- **OMG-HH-0763** — Confirm file closure and expected dimensions before admitting.

- **OMG-HH-0764** — Track originals and generated derivatives separately.

- **OMG-HH-0765** — Display capture group and burst membership in review.

- **OMG-HH-0766** — Prevent silent merging across dissimilar camera settings.

- **OMG-HH-0767** — Allow deliberate manual group edits with new provenance.

- **OMG-HH-0768** — Use source hashes to detect duplicate or renamed frames.

- **OMG-HH-0769** — Retain incomplete captures in recoverable session state.

- **OMG-HH-0770** — Verify grouping on interrupted and overlapping capture sessions.



### M078 — Native-resolution review (P1) · OMG-HH-0771–0780

**Existing integration anchors:** [AlphaPreview.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreview.java), [OverlayView.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/OverlayView.java).

**Benefit and acceptance:** Enable objective at-camera inspection before accepting enhanced image. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0771** — Display reference and candidate at equal native scene magnification.

- **OMG-HH-0772** — Provide synchronized pan on center and edge crops.

- **OMG-HH-0773** — Show native versus interpolated pixel boundaries clearly.

- **OMG-HH-0774** — Overlay confidence and source-selection masks.

- **OMG-HH-0775** — Highlight motion-rejected and reference-fallback regions.

- **OMG-HH-0776** — Show clipping and false-color warning overlays.

- **OMG-HH-0777** — Display supported reconstruction area not just megapixel count.

- **OMG-HH-0778** — Use tile-backed preview to avoid full master decoding.

- **OMG-HH-0779** — Separate preview metrics from full-resolution evaluation.

- **OMG-HH-0780** — Test display orientation and zoom correctness with known patterns.



### M079 — Capture quality feedback (P1) · OMG-HH-0781–0790

**Existing integration anchors:** [AlphaQuality.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaQuality.java), [AlphaBurstReadiness.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaBurstReadiness.java).

**Benefit and acceptance:** Reduce wasted bursts by reporting actionable quality limitations. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0781** — Show independent blur and exposure readiness scores.

- **OMG-HH-0782** — Indicate matched frame count and expected static support.

- **OMG-HH-0783** — Display subpixel coverage quality as simple readiness state.

- **OMG-HH-0784** — Warn about excessive camera displacement or scene movement.

- **OMG-HH-0785** — Show lens/focus/exposure mismatch reason.

- **OMG-HH-0786** — Distinguish missing physical calibration from processing failure.

- **OMG-HH-0787** — Suggest retake only if added samples likely improve quality.

- **OMG-HH-0788** — Preserve quick single-shot operation regardless of warnings.

- **OMG-HH-0789** — Log user override for validation without restricting ordinary photography.

- **OMG-HH-0790** — Compare retake success rate in field user tests.



### M080 — Modern Sony composite RAW NR equivalent (P1) · OMG-HH-0791–0800

**Existing integration anchors:** [AlphaRawPipeline.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawPipeline.java), [AlphaSonyRawBackend.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSonyRawBackend.java).

**Benefit and acceptance:** Implement user-visible 4/8/16/32-frame NR behavior without assuming hardware support. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0791** — Model a mode-specific session manifest with expected shot count.

- **OMG-HH-0792** — Validate camera capture control capability for each supported quantity.

- **OMG-HH-0793** — Capture original ARW for every constituent exposure.

- **OMG-HH-0794** — Provide on-camera bounded-stack mode where profiled.

- **OMG-HH-0795** — Provide offline local recovery path for larger bursts.

- **OMG-HH-0796** — Implement motion-aware weights and reference fallback.

- **OMG-HH-0797** — Surface effective sample count rather than raw count.

- **OMG-HH-0798** — Offer mode comparison at equal exposure and color rendering.

- **OMG-HH-0799** — Retain output sidecar with all used and rejected frames.

- **OMG-HH-0800** — Label physically verified versus host-only functionality.



### M081 — Modern Sony composite HDR equivalent (P1) · OMG-HH-0801–0810

**Existing integration anchors:** [AlphaRawPipeline.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawPipeline.java), [AlphaBracket.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaBracket.java).

**Benefit and acceptance:** Offer a one-intent HDR workflow with recoverable bracket records. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0801** — Choose user-selectable exposure range from tested bracket plans.

- **OMG-HH-0802** — Validate shutter changes through supported readback.

- **OMG-HH-0803** — Keep reference exposure and all originals.

- **OMG-HH-0804** — Capture additional shadow/highlight samples subject to motion limits.

- **OMG-HH-0805** — Run shared parallax-aware registration rather than independent warps.

- **OMG-HH-0806** — Use exposure support masks before radiance estimation.

- **OMG-HH-0807** — Provide linear HDR master and normal preview.

- **OMG-HH-0808** — Display motion and clipping warnings at review.

- **OMG-HH-0809** — Restore original settings even when bracket fails.

- **OMG-HH-0810** — Verify against measured scene radiance and same-exposure NR alternative.



### M082 — Modern Sony extended-resolution equivalent (P1) · OMG-HH-0811–0820

**Existing integration anchors:** [cfa_inverse.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/cfa_inverse.py), [resolution_review.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/resolution_review.py).

**Benefit and acceptance:** Expose 48 MP or 96 MP reconstruction only as a tested computational mode. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0811** — Offer native and high-density output options with explicit interpretation.

- **OMG-HH-0812** — Use real handheld subpixel diversity rather than synthetic pixel shift.

- **OMG-HH-0813** — Provide feedback on missing phase positions.

- **OMG-HH-0814** — Choose high-resolution mode only when valid region confidence qualifies.

- **OMG-HH-0815** — Use proper pixel-area and PSF forward model.

- **OMG-HH-0816** — Produce native fallback if effective sampling is inadequate.

- **OMG-HH-0817** — Report recovered frequency gain instead of claiming sensor upgrade.

- **OMG-HH-0818** — Benchmark scene detail against fixed-scale high-res chart reference.

- **OMG-HH-0819** — Include output dimensions and percent qualified support in metadata.

- **OMG-HH-0820** — Prevent automatic enlargement that lacks reconstructable detail.



### M083 — Modern Sony pixel-shift distinction (P2) · OMG-HH-0821–0830

**Existing integration anchors:** [AlphaNativeProbe.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaNativeProbe.java), [research/NATIVE_RAW_AF.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/research/NATIVE_RAW_AF.md).

**Benefit and acceptance:** Investigate only safe documented capabilities; never command unverified stabilizer movements. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0821** — Inventory read-only capability metadata for sensor-shift control.

- **OMG-HH-0822** — Distinguish ordinary IBIS from documented precision positioning.

- **OMG-HH-0823** — Record absent or unknown control as unsupported.

- **OMG-HH-0824** — Benchmark natural handheld subpixel equivalent as primary mode.

- **OMG-HH-0825** — Avoid writing actuator registers or changing factory protection.

- **OMG-HH-0826** — Check if calibration metadata safely exposes sensor readout origin.

- **OMG-HH-0827** — Measure observed frame shifts from RAW rather than assumed sensor movement.

- **OMG-HH-0828** — Document color sampling versus spatial sampling benefits.

- **OMG-HH-0829** — Compare controlled laboratory references with freehand pipeline.

- **OMG-HH-0830** — Disable true pixel-shift label unless supported and physically validated.



### M084 — Modern Sony pre-capture equivalent (P2) · OMG-HH-0831–0840

**Existing integration anchors:** [AlphaPreviewLifecycle.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewLifecycle.java), [Sequencer.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/Sequencer.java).

**Benefit and acceptance:** Improve moment-selection workflow only to the extent actual capture pipeline permits. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0831** — Inspect supported half-press and preview lifecycle events.

- **OMG-HH-0832** — Measure preview buffer capacity without claiming full RAW access.

- **OMG-HH-0833** — Provide bounded preview-only history for framing review if feasible.

- **OMG-HH-0834** — Investigate supported full-resolution capture trigger separately from preview frames.

- **OMG-HH-0835** — Never save preview JPEG as purported pre-capture RAW.

- **OMG-HH-0836** — Implement post-trigger fast sequence for candid moment selection.

- **OMG-HH-0837** — Set explicit file and memory limits before enabling buffering.

- **OMG-HH-0838** — Avoid continuous unsolicited storage writes.

- **OMG-HH-0839** — Require user-visible activation and disable switch.

- **OMG-HH-0840** — Measure response latency and correct label of available functionality.



### M085 — Modern Sony subject recognition equivalents (P2) · OMG-HH-0841–0850

**Existing integration anchors:** [AlphaSubject.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSubject.java), [AlphaEyeTarget.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaEyeTarget.java).

**Benefit and acceptance:** Improve assistive ROI selection using feasible offline models, not native AF promises. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0841** — Create taxonomy for human animal bird vehicle and general object ROIs.

- **OMG-HH-0842** — Benchmark lightweight face and person detection on actual preview size.

- **OMG-HH-0843** — Assess optional animal/bird detection using licensed local model.

- **OMG-HH-0844** — Measure per-class precision recall and inference latency.

- **OMG-HH-0845** — Quantize model only if accuracy regression stays within gate.

- **OMG-HH-0846** — Map detection confidence to optional focus-area suggestion.

- **OMG-HH-0847** — Support manual category and target selection.

- **OMG-HH-0848** — Avoid automatic subject classification when unsupported by CPU/RAM.

- **OMG-HH-0849** — Track target across frames using deterministic fallback.

- **OMG-HH-0850** — Document unavailable specialized AI processor capabilities honestly.



### M086 — Flicker and illumination detection (P2) · OMG-HH-0851–0860

**Existing integration anchors:** [AlphaExposureMatch.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaExposureMatch.java), [LiveAnalysis.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/LiveAnalysis.java).

**Benefit and acceptance:** Prevent banding and exposure inconsistency in indoor/night captures. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0851** — Monitor frame-level brightness variation in live preview.

- **OMG-HH-0852** — Estimate periodic flicker only with adequate timestamp sampling.

- **OMG-HH-0853** — Detect spatial bands aligned with readout direction.

- **OMG-HH-0854** — Separate flicker from camera auto-exposure changes.

- **OMG-HH-0855** — Recommend compatible shutter settings within verified camera constraints.

- **OMG-HH-0856** — Acquire short test exposures for suspected LED lighting.

- **OMG-HH-0857** — Reject banded frames from precision fusion.

- **OMG-HH-0858** — Use local radiometric confidence when illumination varies.

- **OMG-HH-0859** — Test under controlled 50/60 Hz and variable LED sources.

- **OMG-HH-0860** — Avoid promising hardware anti-flicker synchronization where API unknown.



### M087 — Modern exposure and display aids (P1) · OMG-HH-0861–0870

**Existing integration anchors:** [OverlayView.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/OverlayView.java), [AlphaPreviewGeometry.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewGeometry.java).

**Benefit and acceptance:** Improve capture decisions and reduce clipped or blurred shots. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0861** — Add configurable highlight and midtone zebras with known preview limits.

- **OMG-HH-0862** — Display RGB histogram without calling JPEG histogram RAW.

- **OMG-HH-0863** — Show RAW clipping estimate only after calibrated mapping.

- **OMG-HH-0864** — Provide separate level and horizon indication via verified sensors or visual lines.

- **OMG-HH-0865** — Add exposure preview compensation label when preview gain differs.

- **OMG-HH-0866** — Display aperture/focal lens profile confidence.

- **OMG-HH-0867** — Map focus and crop guides correctly when screen orientation changes.

- **OMG-HH-0868** — Use customizable grid and safe-area overlays.

- **OMG-HH-0869** — Provide optional highlight-priority metering suggestion.

- **OMG-HH-0870** — Measure user selection accuracy on known exposure/focus trials.



### M088 — Modern customizable shot recipes (P1) · OMG-HH-0871–0880

**Existing integration anchors:** [AlphaRecipeStore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRecipeStore.java), [Memories.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/Memories.java).

**Benefit and acceptance:** Make repeatable high-quality behavior available without risky settings changes. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0871** — Version presets for night architecture street portrait and panorama.

- **OMG-HH-0872** — Store capture plan and enhancement parameters separately.

- **OMG-HH-0873** — Define allowable values and validated capability prerequisites.

- **OMG-HH-0874** — Map existing programmable camera buttons only through supported app hooks.

- **OMG-HH-0875** — Offer quick switch between native and computational shooting.

- **OMG-HH-0876** — Preserve original exposure mode on preset exit.

- **OMG-HH-0877** — Provide preview of planned shot count and estimated resource demand.

- **OMG-HH-0878** — Validate incompatible lens or firmware before activation.

- **OMG-HH-0879** — Include parameter provenance in session and derivative metadata.

- **OMG-HH-0880** — Test preset round trips and no hidden state leakage.



### M089 — Camera resource inventory (P0) · OMG-HH-0881–0890

**Existing integration anchors:** [AlphaNativeProbe.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaNativeProbe.java), [camera_dev/api_inventory.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/camera_dev/api_inventory.py).

**Benefit and acceptance:** Establish what camera can do before porting full-resolution processing. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0881** — Measure runtime available Java heap on actual device.

- **OMG-HH-0882** — Measure native allocation availability through safe test buffers.

- **OMG-HH-0883** — Inventory CPU architecture and verified instruction support.

- **OMG-HH-0884** — Measure decoder throughput on supported RAW variants.

- **OMG-HH-0885** — Measure sustained SD card read and write rates on separate test files.

- **OMG-HH-0886** — Record preview FPS and processing contention.

- **OMG-HH-0887** — Measure battery impact per representative session.

- **OMG-HH-0888** — Record thermal indication only through safe exposed API.

- **OMG-HH-0889** — Set workload limits from observed worst-case margins.

- **OMG-HH-0890** — Publish capability registry with device firmware and measured evidence.



### M090 — Streaming RAW and memory (P0) · OMG-HH-0891–0900

**Existing integration anchors:** [RawFile.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawFile.java), [RawTools.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawTools.java).

**Benefit and acceptance:** Support bounded on-camera stacks; avoid crash or degradation during larger processing. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0891** — Read sensor rows or strips on demand from independent originals.

- **OMG-HH-0892** — Reuse fixed-size decode buffers across frames.

- **OMG-HH-0893** — Bound active aligned tiles and intermediate planes.

- **OMG-HH-0894** — Avoid holding 24MP RGB16 frames simultaneously when unnecessary.

- **OMG-HH-0895** — Spill intermediate tiles only to verified writable scratch.

- **OMG-HH-0896** — Use bounded work queue and backpressure.

- **OMG-HH-0897** — Check available space before staged output allocation.

- **OMG-HH-0898** — Interrupt heavy processing on user cancellation safely.

- **OMG-HH-0899** — Measure high-water heap and native memory across burst sizes.

- **OMG-HH-0900** — Fallback to smaller mode rather than process beyond measured budget.



### M091 — Native computational kernels (P2) · OMG-HH-0901–0910

**Existing integration anchors:** [RawCore.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/RawCore.java), [rawcore.c](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/native/jni/rawcore.c).

**Benefit and acceptance:** Port only validated bottlenecks with numeric parity and safe ABI. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0901** — Profile Java decode/register/fuse hotspots before selecting native work.

- **OMG-HH-0902** — Implement reference C kernels for calibrated per-phase accumulation.

- **OMG-HH-0903** — Add optional SIMD only after CPU capability detection.

- **OMG-HH-0904** — Use tiling and sequential memory access for local cache.

- **OMG-HH-0905** — Ensure scalar fallback exists for every accelerated path.

- **OMG-HH-0906** — Check integer rounding and floating tolerance against host fixtures.

- **OMG-HH-0907** — Avoid unbounded allocation and validate input dimensions.

- **OMG-HH-0908** — Build reproducibly for actual supported Android ABI.

- **OMG-HH-0909** — Run deterministic Java/native parity tests.

- **OMG-HH-0910** — Measure speedup and peak memory without compromising quality.



### M092 — Processing job lifecycle (P0) · OMG-HH-0911–0920

**Existing integration anchors:** [AlphaPreviewLifecycle.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewLifecycle.java), [AlphaRawLifecycle.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRawLifecycle.java).

**Benefit and acceptance:** Maintain reliable operation during long or interrupted jobs. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0911** — Use explicit job state machine from capture to published artifact.

- **OMG-HH-0912** — Invalidate stale frame tokens when entering or leaving preview.

- **OMG-HH-0913** — Define cancellation checkpoints between capture and processing stages.

- **OMG-HH-0914** — Release resources on cancellation timeout or exception.

- **OMG-HH-0915** — Persist staged progress and recoverable source manifest.

- **OMG-HH-0916** — Ensure only one camera-setting transaction owns capture state.

- **OMG-HH-0917** — Prevent stale processing result from replacing newer preview.

- **OMG-HH-0918** — Restore capture settings with readback and failure reporting.

- **OMG-HH-0919** — Provide clear processing status and safe pause behavior.

- **OMG-HH-0920** — Test crash interruption and resumed export without original changes.



### M093 — Capture transactions and fallback (P0) · OMG-HH-0921–0930

**Existing integration anchors:** [AlphaSettingsTransaction.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSettingsTransaction.java), [AlphaRestoreGuard.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaRestoreGuard.java).

**Benefit and acceptance:** Zero unintended persistent camera setting changes; maintain ordinary camera usability. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0921** — Record settings before applying a permitted plan.

- **OMG-HH-0922** — Serialize setting access across preview and capture operations.

- **OMG-HH-0923** — Read back applied value before proceeding.

- **OMG-HH-0924** — Detect partial writes and unsupported readback.

- **OMG-HH-0925** — Restore previous confirmed settings in reverse dependency order.

- **OMG-HH-0926** — Implement actual monotonic timeout around verified operations.

- **OMG-HH-0927** — Journal incomplete restoration for safe user-visible recovery.

- **OMG-HH-0928** — Prevent repeated automatic writes on failure.

- **OMG-HH-0929** — Validate user cancel at each transition.

- **OMG-HH-0930** — Test on physical firmware only after explicit authorization.



### M094 — Safe output and recovery (P0) · OMG-HH-0931–0940

**Existing integration anchors:** [AlphaSafeWrite.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSafeWrite.java), [AlphaStagedExport.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStagedExport.java).

**Benefit and acceptance:** No lost originals or partially published images across faults. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0931** — Write derived output to unique temporary path.

- **OMG-HH-0932** — Record intended dimensions dtype and hash before publication.

- **OMG-HH-0933** — Verify full output using independent readback.

- **OMG-HH-0934** — Use atomic rename only on same volume and documented semantics.

- **OMG-HH-0935** — Ensure original ARW paths cannot be selected as output.

- **OMG-HH-0936** — Check insufficient-space behavior before and during export.

- **OMG-HH-0937** — Retain completed uncommitted artifacts for explicit recovery.

- **OMG-HH-0938** — Test card removal and process death with expendable test media.

- **OMG-HH-0939** — Validate sidecar and image are published as coherent session.

- **OMG-HH-0940** — Never delete camera photos automatically during cleanup.



### M095 — Performance and thermal qualification (P0) · OMG-HH-0941–0950

**Existing integration anchors:** [profile_fullframe.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/profile_fullframe.py), [AlphaPreviewBudget.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewBudget.java).

**Benefit and acceptance:** Achieve ≥2x throughput or halve memory where feasible without changing accepted pixels. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0941** — Record wall time per decode alignment fusion render and export stage.

- **OMG-HH-0942** — Measure peak RSS and native allocation with calibrated instrumentation.

- **OMG-HH-0943** — Profile full native resolution on representative burst lengths.

- **OMG-HH-0944** — Compare tile size tradeoffs under equal quality thresholds.

- **OMG-HH-0945** — Use bounded concurrency according to measured CPU and memory limits.

- **OMG-HH-0946** — Reduce preview computation during capture or export load.

- **OMG-HH-0947** — Benchmark battery drain and temperature trends using permitted readings.

- **OMG-HH-0948** — Cancel or pause at conservative tested resource thresholds.

- **OMG-HH-0949** — Run repeated long sessions to detect leaks and slowdown.

- **OMG-HH-0950** — Report speedup separately from photographic gain.



### M096 — Reference dataset and provenance (P0) · OMG-HH-0951–0960

**Existing integration anchors:** [RAW_FIXTURE_MANIFEST.json](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/RAW_FIXTURE_MANIFEST.json), [camera_dev/evidence/](https://github.com/AR1917/Project-Omega/tree/1dfed94843556ed784c9584a55ad26f37e2a5/camera_dev/evidence).

**Benefit and acceptance:** Establish trustworthy matched handheld data and independent ground truth. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0951** — Capture matched 4/8/16-frame architecture bursts at fixed exposure and focus.

- **OMG-HH-0952** — Capture low-light street sequences including moving people and vehicles.

- **OMG-HH-0953** — Capture near/mid/far parallax scenes intentionally shifting position.

- **OMG-HH-0954** — Acquire labeled focus-bracket and exposure-bracket sets.

- **OMG-HH-0955** — Capture darks and flat pairs for both compressed and uncompressed if supported.

- **OMG-HH-0956** — Reserve independent scenes and sessions as holdout set.

- **OMG-HH-0957** — Preserve all original ARWs and verify source hashes.

- **OMG-HH-0958** — Record camera settings lens mode capture time and intentional motion.

- **OMG-HH-0959** — Store synthetic latent truth separately from real pair diagnostics.

- **OMG-HH-0960** — Reject training or tuning on frozen held-out evaluation scenes.



### M097 — Objective resolution benchmark (P0) · OMG-HH-0961–0970

**Existing integration anchors:** [optical_benchmark.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/optical_benchmark.py), [quality_audit.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/quality_audit.py).

**Benefit and acceptance:** Require evidence of genuine 2x gain when claimed; no resolution claim from dimensions alone. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0961** — Measure slanted-edge MTF50 and MTF10 in native coordinate units.

- **OMG-HH-0962** — Measure line pairs per image height on known charts.

- **OMG-HH-0963** — Measure Siemens star separability and aliasing.

- **OMG-HH-0964** — Measure independent natural texture contrast transfer.

- **OMG-HH-0965** — Quantify overshoot and undershoot near sharp edges.

- **OMG-HH-0966** — Measure center corners and intermediate sensor regions.

- **OMG-HH-0967** — Compare equal field of view and identical output viewing scale.

- **OMG-HH-0968** — Use same source burst when testing algorithmic predecessor.

- **OMG-HH-0969** — Report paired confidence intervals across independent scene bursts.

- **OMG-HH-0970** — Require corroboration from chart truth and non-regression metrics before 2x claim.



### M098 — Image quality non-regression (P0) · OMG-HH-0971–0980

**Existing integration anchors:** [camera_dev/regression_gate.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/camera_dev/regression_gate.py), [integrated_quality.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/integrated_quality.py).

**Benefit and acceptance:** Enforce existing strict no-regression contract and distinguish scoped benefit from release success. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0971** — Freeze predecessor source revision and parameter recipe.

- **OMG-HH-0972** — Run existing Python Java and quality regression gates unchanged.

- **OMG-HH-0973** — Add deterministic targeted fixture for each work package.

- **OMG-HH-0974** — Compare RMS DN MTF50 and false-chroma against recorded baseline.

- **OMG-HH-0975** — Add motion-boundary correctness clipping and geometry metrics.

- **OMG-HH-0976** — Measure noise and MTF at matched scene exposure and crop.

- **OMG-HH-0977** — Use paired held-out testing and report per-case not just mean.

- **OMG-HH-0978** — Reject any tracked regression or keep experimental branch disabled.

- **OMG-HH-0979** — Tighten baseline only after demonstrated improvements.

- **OMG-HH-0980** — Record hashes test output failure reasons and exact next task.



### M099 — Physical camera acceptance (P0) · OMG-HH-0981–0990

**Existing integration anchors:** [CAMERA_VALIDATION_RUNBOOK_DEV27.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/CAMERA_VALIDATION_RUNBOOK_DEV27.md), [HARDWARE_VALIDATION.md](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/HARDWARE_VALIDATION.md).

**Benefit and acceptance:** No release claim until actual camera verifies functionality and protections remain intact. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0981** — Confirm ILCE-7M2 firmware 4.01 and supported install workflow.

- **OMG-HH-0982** — Request explicit approval before installing any experimental APK.

- **OMG-HH-0983** — Run read-only capability probe before capture control tests.

- **OMG-HH-0984** — Verify both lens identities and observable focus/exposure readbacks.

- **OMG-HH-0985** — Test original ARW preservation and file output on spare card.

- **OMG-HH-0986** — Measure capture guidance and raw processing resource usage.

- **OMG-HH-0987** — Verify abort and safe setting restoration in representative failures.

- **OMG-HH-0988** — Test standalone shooting with no companion computer and no network.

- **OMG-HH-0989** — Evaluate real matched handheld fixtures against stock outputs and predecessor.

- **OMG-HH-0990** — Maintain explicit host-only/physical/lab/field qualification matrix.



### M100 — Intelligent mode dispatch (P0) · OMG-HH-0991–1000

**Existing integration anchors:** [AlphaCapturePlan.java](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaCapturePlan.java), [omega_pipeline.py](https://github.com/AR1917/Project-Omega/blob/1dfed94843556ed784c9584a55ad26f37e2a5/computational/omega_pipeline.py).

**Benefit and acceptance:** Choose best safe reconstruction automatically instead of forcing all captures through one algorithm. Apply Section 6 predecessor comparison, integrity requirements and strict non-regression gate to each item.


- **OMG-HH-0991** — Classify scene stability using observed motion and alignment support.

- **OMG-HH-0992** — Distinguish matched burst from unmatched independent photographs.

- **OMG-HH-0993** — Route weakly aligned captures to best-frame or noise-only fusion.

- **OMG-HH-0994** — Route well-conditioned complementary sampling to qualified super-resolution.

- **OMG-HH-0995** — Route differently exposed frames to HDR only with calibrated normalization.

- **OMG-HH-0996** — Route focal-plane sequence to focus stacking when verified compatible.

- **OMG-HH-0997** — Route intentional wide overlap sequence to panorama not same-view fusion.

- **OMG-HH-0998** — Respect user-selected anchor and creative layer intent.

- **OMG-HH-0999** — Estimate computational cost and retain native fallback when limits exceeded.

- **OMG-HH-1000** — Log decision with alternative mode quality evidence and explain rejection.



## 8A. OmniView extension — wide-baseline and multi-distance capture

The original 1,000 tasks are retained with stable IDs. The following 200 tasks extend panorama bundle adjustment (OMG-HH-0604) into object-centric calibrated geometry, visibility-aware surface reconstruction and genuine close-up detail transfer. Reuse existing registration and provenance rather than duplicating them. A surface seen only from the rear cannot sharpen the front. Unknown surfaces remain unknown. Geometry and appearance must be validated separately. Camera-native guidance and bounded fusion take precedence; full geometry solving is experimental on the ILCE-7M2 until profiling proves feasibility. Offline host validation is not a camera deployment claim.

**Technical references for the extension (bibliographic pointers, not newly web-verified):** Schönberger and Frahm, Structure-from-Motion Revisited, CVPR 2016; Schönberger et al., Pixelwise View Selection for Unstructured Multi-View Stereo, ECCV 2016; Hartley and Zisserman, Multiple View Geometry in Computer Vision, 2nd ed.; Wronski et al., Handheld Multi-Frame Super-Resolution, SIGGRAPH 2019. Use calibrated projection, robust bundle adjustment, visibility tests and measured optical footprints; do not use generative completion.

**Execution order:** M101–102 and M113 first; M103–108 and M115 next; M119 benchmark throughout; M109–112, M114, M116–118 and M120 only behind capability gates. Compare against both the stock single RAW and the immediately preceding implementation. A doubled output grid is not proof of doubled optical resolution.

### M101 — Wide-baseline correspondence (P0)

**Existing integration anchor:** `computational/geometry_advanced.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve false accepted matches on labeled wide-baseline pairs. Apply Section 6 to every task.

- **OMG-HH-1001** — Index scale-space descriptors across view graph.
- **OMG-HH-1002** — Apply affine-covariant patch normalization.
- **OMG-HH-1003** — Match reciprocal descriptors across viewpoint bins.
- **OMG-HH-1004** — Reject repeated facade patterns using neighborhood topology.
- **OMG-HH-1005** — Use epipolar-guided second-pass matching.
- **OMG-HH-1006** — Separate object matches from background matches.
- **OMG-HH-1007** — Estimate match uncertainty from descriptor ambiguity.
- **OMG-HH-1008** — Recover tracks across missing intermediate views.
- **OMG-HH-1009** — Test extreme foreshortening against held-out landmarks.
- **OMG-HH-1010** — Reject disconnected object identities.

### M102 — Camera pose recovery (P0)

**Existing integration anchor:** `computational/geometry_advanced.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve held-out reprojection error versus panorama-only initialization. Apply Section 6 to every task.

- **OMG-HH-1011** — Estimate calibrated essential matrix for translated cameras.
- **OMG-HH-1012** — Resolve cheirality using positive-depth support.
- **OMG-HH-1013** — Initialize poses from highest-parallax reliable pair.
- **OMG-HH-1014** — Triangulate tracks with uncertainty bounds.
- **OMG-HH-1015** — Add cameras by robust perspective-n-point estimation.
- **OMG-HH-1016** — Optimize focal length only when identifiable.
- **OMG-HH-1017** — Constrain principal point using lens calibration.
- **OMG-HH-1018** — Detect pure rotation degeneracy.
- **OMG-HH-1019** — Detect planar-scene pose ambiguity.
- **OMG-HH-1020** — Export pose covariance and scale ambiguity.

### M103 — Object-centric geometry (P1)

**Existing integration anchor:** `computational/geometry_advanced.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve surface depth error on calibrated object fixtures. Apply Section 6 to every task.

- **OMG-HH-1021** — Build object-bounded sparse point cloud.
- **OMG-HH-1022** — Estimate per-point viewing direction support.
- **OMG-HH-1023** — Compute plane-sweep depth hypotheses.
- **OMG-HH-1024** — Refine depth with photometric consistency.
- **OMG-HH-1025** — Use inverse-depth sampling for distant surfaces.
- **OMG-HH-1026** — Fuse depth maps in a common object coordinate system.
- **OMG-HH-1027** — Estimate normals from local depth neighborhoods.
- **OMG-HH-1028** — Reject floating geometry with multi-view support.
- **OMG-HH-1029** — Preserve thin structures with edge-aware depth discontinuities.
- **OMG-HH-1030** — Export measured geometry with unknown regions explicitly marked.

### M104 — Visibility and occlusion (P0)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve false visibility assignments on layered scenes. Apply Section 6 to every task.

- **OMG-HH-1031** — Project source depth into target camera.
- **OMG-HH-1032** — Perform uncertainty-aware z-buffer visibility.
- **OMG-HH-1033** — Detect foreground occluders by depth ordering.
- **OMG-HH-1034** — Mark disoccluded target pixels as unsupported.
- **OMG-HH-1035** — Check reciprocal visibility between views.
- **OMG-HH-1036** — Dilate uncertain boundaries by projected footprint.
- **OMG-HH-1037** — Reject grazing-angle observations.
- **OMG-HH-1038** — Separate self-occlusion from external occlusion.
- **OMG-HH-1039** — Track visibility per surface sample.
- **OMG-HH-1040** — Verify opposite-side images contribute no hidden-surface pixels.

### M105 — Cross-distance detail (P0)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Double supported local sampling density where close-up coverage permits. Apply Section 6 to every task.

- **OMG-HH-1041** — Compute surface texel footprint from camera Jacobian.
- **OMG-HH-1042** — Rank close-up samples by projected optical resolution.
- **OMG-HH-1043** — Normalize detail frequency to target surface units.
- **OMG-HH-1044** — Select source pyramid level from anisotropic footprint.
- **OMG-HH-1045** — Transfer only frequencies supported by source MTF.
- **OMG-HH-1046** — Use near-view patches to refine distant-view texture.
- **OMG-HH-1047** — Reject detail transfer across depth discontinuities.
- **OMG-HH-1048** — Preserve wide-shot framing during local enhancement.
- **OMG-HH-1049** — Blend resolution transitions without halos.
- **OMG-HH-1050** — Report measured local resolution rather than canvas dimensions.

### M106 — Surface RAW reconstruction (P1)

**Existing integration anchor:** `computational/verified_arw.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve reconstruction error on calibrated multi-distance synthetic surfaces where feasible. Apply Section 6 to every task.

- **OMG-HH-1051** — Project individual CFA samples onto surface coordinates.
- **OMG-HH-1052** — Model projected pixel area on oblique surfaces.
- **OMG-HH-1053** — Integrate lens PSF in surface coordinates.
- **OMG-HH-1054** — Accumulate per-color observation weights.
- **OMG-HH-1055** — Solve surface radiance using robust data fidelity.
- **OMG-HH-1056** — Regularize only unsupported high frequencies.
- **OMG-HH-1057** — Propagate RAW shot and read noise through projection.
- **OMG-HH-1058** — Reject saturated source samples per channel.
- **OMG-HH-1059** — Render surface estimates back into reference camera.
- **OMG-HH-1060** — Compare rendered observations with held-out RAW samples.

### M107 — View-dependent appearance (P0)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve reflection contamination on labeled glossy objects. Apply Section 6 to every task.

- **OMG-HH-1061** — Detect specular residuals across viewing angles.
- **OMG-HH-1062** — Separate diffuse support from view-specific highlights.
- **OMG-HH-1063** — Estimate angular appearance consistency.
- **OMG-HH-1064** — Preserve reference-view reflections.
- **OMG-HH-1065** — Reject transparent surfaces from diffuse fusion.
- **OMG-HH-1066** — Detect polarization-filter changes between captures.
- **OMG-HH-1067** — Identify moving shadows across views.
- **OMG-HH-1068** — Mask illumination discontinuities on surface atlas.
- **OMG-HH-1069** — Handle metallic surfaces using reference-only fallback.
- **OMG-HH-1070** — Report appearance-model failure per surface.

### M108 — Multi-view radiometry (P1)

**Existing integration anchor:** `computational/verified_arw.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve radiance mismatch on matched diffuse surface patches. Apply Section 6 to every task.

- **OMG-HH-1071** — Estimate exposure gain from shared surface samples.
- **OMG-HH-1072** — Fit black offset only with calibrated evidence.
- **OMG-HH-1073** — Normalize vignetting before surface comparisons.
- **OMG-HH-1074** — Estimate white balance differences from neutral overlap.
- **OMG-HH-1075** — Reject aperture-dependent blur mismatch for detail fusion.
- **OMG-HH-1076** — Distinguish illumination changes from exposure changes.
- **OMG-HH-1077** — Merge unsaturated bracket samples in surface coordinates.
- **OMG-HH-1078** — Propagate exposure uncertainty into texture weights.
- **OMG-HH-1079** — Preserve reference tone mapping for inconsistent lighting.
- **OMG-HH-1080** — Validate radiance against held-out exposure brackets.

### M109 — Texture atlas (P1)

**Existing integration anchor:** `computational/omega_pano.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve visible seam error on calibrated textured objects. Apply Section 6 to every task.

- **OMG-HH-1081** — Partition geometry into locally coherent charts.
- **OMG-HH-1082** — Allocate texel density from observed source resolution.
- **OMG-HH-1083** — Choose chart boundaries along geometric discontinuities.
- **OMG-HH-1084** — Assign best source view per chart.
- **OMG-HH-1085** — Optimize seams using surface radiance disagreement.
- **OMG-HH-1086** — Blend only geometrically compatible chart borders.
- **OMG-HH-1087** — Pad atlas islands without inventing visible texture.
- **OMG-HH-1088** — Store per-texel observation counts.
- **OMG-HH-1089** — Export atlas with validity mask.
- **OMG-HH-1090** — Verify round-trip atlas projection against original views.

### M110 — Virtual viewpoint (P2)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Zero fabricated pixels in unsupported regions of validation renders. Apply Section 6 to every task.

- **OMG-HH-1091** — Define reference camera projection from recovered pose.
- **OMG-HH-1092** — Render observed surfaces into selected target view.
- **OMG-HH-1093** — Limit virtual pose to supported viewing envelope.
- **OMG-HH-1094** — Compute target-view coverage before rendering.
- **OMG-HH-1095** — Expose holes as transparent or explicitly unknown.
- **OMG-HH-1096** — Use reference-view appearance when angular support is weak.
- **OMG-HH-1097** — Render depth and confidence alongside RGB.
- **OMG-HH-1098** — Prevent backface texture leakage.
- **OMG-HH-1099** — Compare novel-view render against withheld real photograph.
- **OMG-HH-1100** — Label virtual render separately from original photograph.

### M111 — 360 object reconstruction (P2)

**Existing integration anchor:** `computational/geometry_advanced.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve missing observed surface area versus initial sparse reconstruction. Apply Section 6 to every task.

- **OMG-HH-1101** — Partition orbit into angular sectors.
- **OMG-HH-1102** — Detect missing rear-side coverage.
- **OMG-HH-1103** — Connect upper and lower orbit tracks.
- **OMG-HH-1104** — Align multiple capture rings using shared landmarks.
- **OMG-HH-1105** — Detect inconsistent loop closure scale.
- **OMG-HH-1106** — Separate support platform from object geometry.
- **OMG-HH-1107** — Preserve open boundaries rather than hallucinating watertight mesh.
- **OMG-HH-1108** — Export point cloud with coordinate metadata.
- **OMG-HH-1109** — Export textured mesh with unknown surfaces flagged.
- **OMG-HH-1110** — Validate coverage against independently captured orbit.

### M112 — Multi-view capture guidance (P0)

**Existing integration anchor:** `OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve unusable capture sets in paired field trials. Apply Section 6 to every task.

- **OMG-HH-1111** — Display angular coverage from estimated poses.
- **OMG-HH-1112** — Recommend next viewpoint based on uncovered surface.
- **OMG-HH-1113** — Warn when baseline is too large for correspondence.
- **OMG-HH-1114** — Warn when baseline is too small for triangulation.
- **OMG-HH-1115** — Guide photographer toward overlapping close-ups.
- **OMG-HH-1116** — Indicate motion blur before accepting frame.
- **OMG-HH-1117** — Warn when zoom or aperture changes invalidate calibration.
- **OMG-HH-1118** — Detect low-texture areas requiring additional angles.
- **OMG-HH-1119** — Provide manual object region selection.
- **OMG-HH-1120** — Allow normal shutter operation during guidance.

### M113 — Session grouping (P0)

**Existing integration anchor:** `OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSessionCapabilities.java` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve incorrect cross-object grouping on mixed sessions. Apply Section 6 to every task.

- **OMG-HH-1121** — Assign stable object-session identifier.
- **OMG-HH-1122** — Group frames by visual identity rather than timestamp alone.
- **OMG-HH-1123** — Allow manual split of mixed object sessions.
- **OMG-HH-1124** — Allow manual merge with geometry verification.
- **OMG-HH-1125** — Track lens and focal metadata per view.
- **OMG-HH-1126** — Record capture order without assuming adjacency.
- **OMG-HH-1127** — Detect duplicate observations by source hash.
- **OMG-HH-1128** — Preserve session state after interruption.
- **OMG-HH-1129** — Record intentional exposure brackets within each viewpoint.
- **OMG-HH-1130** — Reject incompatible sessions before reconstruction.

### M114 — Multi-view layer editing (P1)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Zero source modification and exact deterministic recipe replay. Apply Section 6 to every task.

- **OMG-HH-1131** — Create surface-linked detail layer.
- **OMG-HH-1132** — Create per-view exposure contribution layer.
- **OMG-HH-1133** — Create editable visibility exclusion mask.
- **OMG-HH-1134** — Create depth-boundary protection layer.
- **OMG-HH-1135** — Expose source-view selection per surface.
- **OMG-HH-1136** — Support reference-only override per region.
- **OMG-HH-1137** — Store virtual camera as non-destructive recipe.
- **OMG-HH-1138** — Track texture atlas version in layer dependencies.
- **OMG-HH-1139** — Invalidate dependent layers after geometry changes.
- **OMG-HH-1140** — Export flattened derivative with layer provenance.

### M115 — Confidence and provenance (P0)

**Existing integration anchor:** `computational/verified_arw.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve false high-confidence surface predictions on held-out fixtures. Apply Section 6 to every task.

- **OMG-HH-1141** — Store source pixel coordinates for reconstructed texels.
- **OMG-HH-1142** — Propagate pose covariance to projected sample uncertainty.
- **OMG-HH-1143** — Propagate depth uncertainty to correspondence weights.
- **OMG-HH-1144** — Record per-view rejection reasons.
- **OMG-HH-1145** — Calibrate confidence against withheld views.
- **OMG-HH-1146** — Map local effective resolution by surface patch.
- **OMG-HH-1147** — Distinguish interpolation from observed detail.
- **OMG-HH-1148** — Store source hashes in surface manifest.
- **OMG-HH-1149** — Expose unsupported coverage fraction in export metadata.
- **OMG-HH-1150** — Verify provenance links after session relocation.

### M116 — Architecture-specific reconstruction (P1)

**Existing integration anchor:** `computational/omega_pano.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve facade line deviation and duplicate-window errors. Apply Section 6 to every task.

- **OMG-HH-1151** — Detect dominant facade planes from recovered geometry.
- **OMG-HH-1152** — Fit plane coordinates with robust line constraints.
- **OMG-HH-1153** — Rectify each facade independently.
- **OMG-HH-1154** — Keep corner boundaries separate between planes.
- **OMG-HH-1155** — Resolve repetitive windows using global pose context.
- **OMG-HH-1156** — Fuse close-up facade tiles at measured scale.
- **OMG-HH-1157** — Preserve architectural straight lines during rendering.
- **OMG-HH-1158** — Handle recessed windows as separate depth layers.
- **OMG-HH-1159** — Generate orthographic elevation only when requested.
- **OMG-HH-1160** — Report local resolution and geometric scale uncertainty.

### M117 — Dynamic subject protection (P0)

**Existing integration anchor:** `computational/handheld_overlay.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Halve moving-object ghost area on labeled multi-view scenes. Apply Section 6 to every task.

- **OMG-HH-1161** — Detect inconsistent 3D tracks from moving subjects.
- **OMG-HH-1162** — Separate rigid object motion from camera motion.
- **OMG-HH-1163** — Reject nonrigid regions from static surface reconstruction.
- **OMG-HH-1164** — Preserve reference person silhouette.
- **OMG-HH-1165** — Detect foliage motion across viewpoints.
- **OMG-HH-1166** — Reject moving vehicles from static architecture texture.
- **OMG-HH-1167** — Detect temporal changes in object configuration.
- **OMG-HH-1168** — Track capture time per surface contribution.
- **OMG-HH-1169** — Require explicit creative mode for temporal composites.
- **OMG-HH-1170** — Validate reference fallback on moving foregrounds.

### M118 — Bounded camera execution (P0)

**Existing integration anchor:** `OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaSessionCapabilities.java` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Meet measured device resource limits without original loss. Apply Section 6 to every task.

- **OMG-HH-1171** — Estimate graph memory before admitting session.
- **OMG-HH-1172** — Cap feature tracks according to measured heap.
- **OMG-HH-1173** — Stream source tiles instead of loading all RAWs.
- **OMG-HH-1174** — Checkpoint pose graph before expensive stages.
- **OMG-HH-1175** — Schedule reconstruction only when camera is idle.
- **OMG-HH-1176** — Cancel processing on shutter request.
- **OMG-HH-1177** — Suspend work on firmware thermal warning.
- **OMG-HH-1178** — Use low-resolution guidance when full solve exceeds budget.
- **OMG-HH-1179** — Export offline job manifest for unsupported processing.
- **OMG-HH-1180** — Verify recovery after power interruption.

### M119 — Multi-view benchmark suite (P0)

**Existing integration anchor:** `computational/geometry_advanced.py` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Require paired predecessor results and no strict gate regression. Apply Section 6 to every task.

- **OMG-HH-1181** — Capture calibrated planar target from multiple distances.
- **OMG-HH-1182** — Capture stepped-depth target from translated positions.
- **OMG-HH-1183** — Capture full object orbit with held-out angles.
- **OMG-HH-1184** — Capture glossy object under fixed illumination.
- **OMG-HH-1185** — Capture repetitive architectural facade.
- **OMG-HH-1186** — Capture moving foreground over static background.
- **OMG-HH-1187** — Capture weak-texture object with controlled baseline.
- **OMG-HH-1188** — Measure reprojection error in native pixels.
- **OMG-HH-1189** — Measure surface resolution using calibrated texture charts.
- **OMG-HH-1190** — Measure novel-view fidelity only over observed support.

### M120 — OmniView mode dispatch (P0)

**Existing integration anchor:** `OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaStackCapture.java` (candidate integration point, not a claim of existing functionality).

**Module acceptance:** Zero unsafe fusion admissions on adversarial test set. Apply Section 6 to every task.

- **OMG-HH-1191** — Classify micro-motion bursts versus wide-baseline sessions.
- **OMG-HH-1192** — Route pure rotation to panorama pipeline.
- **OMG-HH-1193** — Route planar close-ups to surface mosaic pipeline.
- **OMG-HH-1194** — Route translated multi-depth scenes to geometry pipeline.
- **OMG-HH-1195** — Route opposite-side captures to separate surface charts.
- **OMG-HH-1196** — Route insufficient overlap to independent originals.
- **OMG-HH-1197** — Select native-size fallback for uncertain reconstruction.
- **OMG-HH-1198** — Expose experimental status for unverified camera capabilities.
- **OMG-HH-1199** — Require explicit opt-in for virtual-view exports.
- **OMG-HH-1200** — Publish mode decision and measured evidence in session report.


## 9. Maintainer handoff

Before implementing the first item, check whether main has advanced since the pinned revision. Read repository instructions and reconcile the IDs against the existing MASTER_REQUIREMENTS and REQUIREMENT_TRACEABILITY files. Create an opt-in branch or checkpoint after the repository's stated verification steps, use source/fixture hashes, maintain exact next task, and never relax existing thresholds. An improvement requires evidence, not just a new file or passing mock.

Make the first tangible deliverable a universal registration result for matched handheld RAWs with calibrated confidence, masks and holdout residuals, plus a conservative native-sized noise fusion candidate. The first high-resolution release candidate should be benchmarked at the native field of view against a genuine chart reference. Don't ship an enlargement mode as a resolution gain because it exports more pixels.

The accompanying ledger CSV contains the same 1,200 unique stable IDs, module, implementation action, source anchors, acceptance target, priority and blank evidence fields. Use it as a planning/import aid, not a replacement for the repository's existing requirement traceability. This roadmap is a separate development specification. No repository changes or benchmark runs were made while writing it.

**End of specification.**
