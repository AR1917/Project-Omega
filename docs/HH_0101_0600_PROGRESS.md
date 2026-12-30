# HH-0101 through HH-0600 execution checkpoint

The requested numbers are ledger action IDs, spanning M011 through M060. This checkpoint advances parts of M011 and M060. It leaves all acceptance statuses unchanged pending the task-specific evidence required by the ledger.

| Actions | Host evidence | Still required |
|---|---|---|
| 0103–0106 and 0109 | Per-tile Bayer phase occupation, periodic duplicate suppression, singular values and greedy observation selection. The synthetic evidence file camera_dev/evidence/hh0101-cfa-sampling.json shows a well-supported tile and a tile with one unsupported phase. | Measured shifts, local support from real matched bursts, and optical validation. The condition number describes a four-frequency sampling matrix. |
| 0591–0600 | Duration-weighted ND integration is available in Studio. The CLI preserved the reference outside overlap and tests measure the observed-duration confidence. | Source timing calibration, temporal gaps, moving highlights, and real-scene comparisons remain open. |

Run python -m computational.cfa_sampling_report observations.json with an array shifts_yx in sensor pixels and weights shaped tile × frame × four Bayer phases. A zero weight denotes excluded evidence. The output estimates geometric coverage. It cannot verify added resolution.

For already aligned linear TIFFs run omega-studio nd products a.tiff b.tiff --aligned --durations 1 3. Use actual observed durations in seconds. Each pixel is normalized over its available observations. The confidence TIFF reports the fraction of requested weight that reached that pixel. Missing time intervals are excluded. Existing unweighted ND behavior is preserved when durations are omitted.

## M012 and M013 patch experiment

Actions 0111–0115 and 0117–0119 gained a separate RGB latent model with absolute Bayer origins, continuous translations, rectangular sensor integration and an optional supplied PSF. Inner-product tests cover 1×, √2× and 2× grids. The experiment currently covers translations and does not calibrate compressed ARW noise or camera optics.

Actions 0121, 0122, 0125, and 0127–0129 gained partial host evidence through a patch-scale, reference-anchored, nonnegative weighted solver and a held-out prediction check. Zero-weight samples provide no evidence. The support map measures observation mass and does not certify inverse conditioning. Unsupported coordinates retain the supplied reference. Run python -m computational.benchmark_omega_cfa_model to reproduce the synthetic rectangle result in camera_dev/evidence/hh0112-area-model.json.

The experiment remains separate from production processing. Full-frame memory, measured PSFs, real CFA fixtures, preconditioned convergence and resolution qualification remain open. This checkpoint closes no ledger acceptance gates.

## M015, M035 and M038

- HH-0142–0145 and HH-0150 have partial host coverage through the phase-preserving two-band filter and separate contribution report. The filter keeps the reference where its footprint crosses excluded support. Frequency calibration and more held-out scenes remain open.
- HH-0341–0345 and HH-0347–0349 have partial host coverage through inverse-variance weighting, effective sample counts and a known-noise benchmark. Estimated variance assumes independent samples. The helper requires already aligned mosaics with matching calibration and explicit motion masks. It does not automatically qualify a RAW stack.
- M038 has a row-profile experiment that requires separate calibration and validation darks. The synthetic test reduces row error by more than half in each Bayer phase and preserves clipped samples. Measured thermal and ISO behavior, column correction and real Sony darks remain pending.

Run python computational/benchmark_omega_temporal.py to regenerate the known-noise comparison.

M040 now also has an opt-in floating radiance merge with independently supplied exposure ratios and noise variances. Its synthetic step wedge recovers a reference-clipped highlight from a valid short exposure. If motion excludes the short exposure, a clipped reference remains flagged as invalid. Capture linearity, motion-mask generation and real step-wedge metrics remain open.

M039 has a host-only shutter adviser. It flags clipping per Bayer phase, suggests a shorter probe for clipped highlights, and offers a longer shadow observation only within a supplied motion budget. It does not infer actual clipped radiance or qualify camera shutter readback.

## M053 low-light color

HH-0522–0524, HH-0527–0528 and HH-0530 gained partial host evidence through independent R–G and B–G variance shrinkage on linear sRGB. The derived TIFF is separate from the source, and the protection mask, strong boundaries and clipping checks preserve excluded locations. A synthetic chart measured 9.17 to 3.81 DN chroma RMS with no protected changes and only floating-point luminance error. No Sony calibration or actual low-light chart measurements are implied.

Run python -m computational.omega_lowlight linear.tif derived.tif --white 4095 --variance 109 58 with the actual white level and calibrated chroma variances in DN squared. The example variances come from the synthetic fixture and are not camera defaults. Raw inputs, automatic white balance and registered auxiliary chroma transfer are separate work.

## M037, M042 and M059 offline experiments

- HH-0361–0367 have partial host coverage from per-phase spectral processing with overlapping windows, bounded edge normalization, calibrated noise input and explicit motion exclusion. The synthetic comparison for HH-0368–0370 is in camera_dev/evidence/hh0361-spectral.json. Spectral RMS beat the reference but lost to a simple mean on both aligned fixtures. No default uses it. Real motion, seams and usable detail need further qualification.
- M042 gained an explicit ambient/flash blend for matched linear RGB and supplied color gains. Clipped pixels, motion and unsupported boundaries retain ambient. The synthetic test checks channel math and masks. Flash capture, timing and color calibration are open.
- M059 gained a repeated point-source detector with a sky mask, supplied defect exclusion and width and peak SNR measurements. A synthetic test rejects a transient point, a persistent masked detector defect and a foreground point. Real sky alignment, calibration, limiting SNR and astrophotography acceptance remain open.

## M032 and M033 motion diagnostics

HH-0311–0316 and HH-0320 gained host-only preview diagnostics using mutually consistent tracks inside a supplied background mask. The calculation requires measured sample age, frame spacing and preview-to-sensor scale. Tests recover a known background translation despite a masked moving subject and abstain for stale or featureless previews. Live camera timing and keeper-rate validation remain open.

HH-0324–0325 and HH-0327–0330 gained a calibrated trajectory PSF and two bounded inverses for offline linear RGB patches. The Wiener path rejects severe frequency attenuation. Both paths preserve the source at boundaries, and patches containing clipped highlights are withheld. The comparison in camera_dev/evidence/hh0325-motion-deblur.json uses a synthetic edge and texture. Run python computational/benchmark_omega_motion_blur.py to reproduce it. Blind PSF estimation, spatially varying blur and real motion charts remain open. Neither camera guidance nor deblur is enabled by default.

M050 gained host-only focus peaking on calibrated linear luminance and an off-center native loupe. A two-scale test flags edges above the noise floor and excludes clipped regions. The loupe exposes its crop origin and uses only integer pixel repetition for display. Live view integration, focus trends on actual samples and blinded shooting trials remain open.

## M049 and M051 offline assistance

HH-0481–0484 and HH-0486–0490 gained host evidence through a fixed-size bounded tracker for a user-selected ROI. It reports image-space velocity and prediction residual, rejects ambiguous matches and stale frames, and latches loss until manual reselection. Automatic identity reacquisition, camera preview integration and keeper rate are pending. Run python -m computational.omega_tracking --roi 25 90 40 36 --fps 25 first.png next.png for ordered offline previews. The 20-frame synthetic translation and duplicate-target benchmark is camera_dev/evidence/hh0490-subject-tracking.json.

HH-0501–0507 and HH-0509 gained partial host evidence through aperture advice with caller-supplied center and corner MTF, a thin-lens depth estimate and a fixed-ISO exposure ceiling. The adviser can abstain when no measured aperture satisfies both constraints. Measured Sony lens data, focus-stack guidance and field keeper comparisons remain open.

## M043 and M058 manual bracketing and macro

HH-0423–0424 and HH-0428–0430 have partial host coverage from near-to-far manual bracket planning and measured-position coverage checks. The planner assumes a thin lens, reports maximum modeled magnification, refuses an insufficient frame budget and flags gaps or reversed and stalled steps. The caller supplies the near/far range and permissible blur. It does not operate the focus motor or read camera positions.

HH-0571–0572 and HH-0575–0580 gained partial host coverage from a macro compositor that accepts already aligned RGB and independently supplied motion and geometry masks. It excludes clipped pixels, uses the shared focus score and preserves the reference around uncertain source boundaries. A synthetic half-sharp target measured 60.81 DN reference RMS, 48.16 DN simple mean and 44.33 DN guarded RMS, with no changes inside the excluded region. Depth-dependent alignment, field charts and real close-focus calibration remain open.

Run python -m computational.omega_macro .42 .46 --focal-mm 50 --aperture 5.6 --coc-mm .015 for the synthetic planning example. Pass actual measured positions via the measured option to check coverage. Reproduce the patch experiment with python computational/benchmark_omega_macro.py.

## M021–M023 CFA sensor calibration

- HH-0201, HH-0204, HH-0209 and HH-0212, HH-0218–0219 now have host evidence through independent per-phase shot/read fits, held-out dark pedestal and variance checks, and rejection of out-of-range flat exposures. The measured pedestal and read variance are reported separately. Row-specific readout, saturation linearity, serial/ISO and temperature qualification and real Sony datasets remain open.
- HH-0221–0226 and HH-0228–0230 gained partial host evidence through persistent CFA defect maps, transient separation, row and column classification, and repairs using declared same-phase neighbors or independently supported aligned observations. The provenance map distinguishes those repairs and leaves unsupported sites alone. The synthetic injected-defect benchmark found all 66 sites with zero false replacements. Calibration across ISO and shutter and field recall remain unverified.

Run python computational/benchmark_omega_sensor_calibration.py to reproduce the injected defects and held-out fits recorded in camera_dev/evidence/hh0212-cfa-calibration.json. Supply separate, matched dark and uniform flat captures for physical calibration. Production defaults remain unchanged.
