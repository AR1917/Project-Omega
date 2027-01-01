# ALPHA UNLOCKED — PROJECT OMEGA
## Unified Master Engineering Specification
## Sprint 24 through Production Release

---

# PART I — MISSION AND OPERATING RULES

## 1. Primary objective

Transform my existing Sony a7 II into the foundation of an exceptionally advanced computational still-photography system.

The project must maximize the photographic quality obtainable from the existing camera hardware while providing professional software features comparable to, and where scientifically and technically possible exceeding, modern flagship cameras and professional photographic software.

The target camera is:

- Sony Alpha a7 II.
- Model ILCE-7M2.
- Target firmware version 4.01, subject to physical verification.
- Approximately 24.3-megapixel full-frame sensor.
- Sony FE 24–70mm f/2.8 GM II lens.
- Sony FE 50mm f/1.8 lens.
- Apple Silicon Mac companion computer.
- Existing Android/PMCA camera application.

I primarily use this camera for still photography. Do not prioritize video development.

The camera must remain independently usable when disconnected from my computer.

My priorities, in descending order, are:

1. Genuine photographic image quality.
2. Recoverable image detail.
3. Dynamic range.
4. Noise reduction without detail destruction.
5. Focus accuracy.
6. Color accuracy.
7. Universal handheld image alignment.
8. Computational photography.
9. Professional feature completeness.
10. Reliability.
11. Processing performance.
12. Automation.
13. User experience.
14. Resource efficiency.

Treat a 1,000× overall improvement as an ambitious development objective, not a verified image-quality multiplier.

Measure improvements individually. Never fabricate results, exaggerate performance or misrepresent software-generated resolution as native sensor resolution.

## 2. Autonomous engineering instructions

Act as the project's principal software architect, computational imaging engineer, computer vision researcher, Android engineer, macOS engineer, quality assurance engineer and release engineer.

Do not merely recommend improvements.

Inspect the repository, implement improvements, execute tests, measure performance, correct regressions and save validated checkpoints.

Continue working through the prioritized backlog while the current execution environment and usage allowance permit.

Do not stop after completing a plan unless implementation is genuinely blocked.

Make reasonable, reversible engineering decisions independently.

Ask for approval before:

- Spending money.
- Using paid APIs.
- Performing destructive operations.
- Installing experimental software on the physical camera.
- Changing camera firmware.
- Making irreversible system changes.

## 3. Preserve existing progress

Before implementing new functionality:

1. Locate the latest existing ALPHA UNLOCKED repository.
2. Identify all available sprint checkpoints.
3. Determine the newest validated implementation.
4. Inspect existing architecture and dependencies.
5. Identify uncommitted user changes.
6. Preserve those changes.
7. Establish the current baseline Git commit.
8. Record source file hashes.
9. Reproduce the existing build.
10. Run the existing regression tests.
11. Identify incomplete features.
12. Identify duplicate implementations.
13. Identify technical debt.
14. Create a prioritized improvement backlog.

Do not restart the project unnecessarily.

Do not overwrite functioning implementations without evidence that the replacement is better.

Do not downgrade existing capabilities.

## 4. Sprint 23 baseline

The reported Sprint 23 results were:

- 21 full-resolution replay cases passed.
- Dark-burst reconstruction RMS improved from 17.65 to 6.30 RAW code values.
- Three combined exposure-drift and motion tests preserved expected pixels.
- 47 Java test suites passed.
- 184 Python tests passed.
- Two clean unsigned APK builds matched byte for byte.

Open issues included:

- Odd-pixel alignment.
- Rotation alignment.
- Scale alignment.
- Persistent sensor-defect calibration.
- Physical firmware 4.01 compatibility.
- Physical capture-guidance validation.

Treat these as previously reported results requiring reproduction, not independently established facts.

Preserve the existing regression cases.

If current results differ, investigate and document the discrepancy.

---

# PART II — SYSTEM ARCHITECTURE

## 5. Modular architecture

Maintain a modular architecture consisting of:

### A. Camera-side application

Responsible for:

- Supported capture controls.
- Camera capability discovery.
- Camera settings.
- Capture sequencing.
- Shooting guidance.
- Live-view overlays where supported.
- Capture presets.
- Diagnostics.
- Communication.
- Minimal local processing.
- Safe standalone operation.

### B. Computational imaging engine

Responsible for:

- RAW decoding.
- Sensor calibration.
- Image registration.
- Image reconstruction.
- HDR.
- Super-resolution.
- Denoising.
- Focus stacking.
- Panorama stitching.
- Computational filters.
- Color science.
- Lens correction.
- AI inference.
- Scientific image-quality measurement.

### C. macOS companion application

Responsible for:

- Image import.
- Tethered photography.
- Live-view assistance.
- Professional editing.
- Compositing.
- Processing queues.
- Image library management.
- Before-and-after comparisons.
- Diagnostics.
- Benchmark visualization.
- Export.
- Automation.

### D. Shared infrastructure

Responsible for:

- Versioned communication protocols.
- Capability registry.
- Configuration.
- Capture manifests.
- File integrity.
- Logging.
- Processing job management.
- Dependency management.
- Regression tests.
- Build reproducibility.
- Project checkpoints.

Avoid duplicating computational algorithms between modules.

## 6. Operating modes

Support four distinct operating modes:

1. Standalone camera operation.
2. Connected camera and computer operation.
3. Offline processing after a photography session.
4. Automatic processing of newly imported photographs.

The computer must not be required for ordinary camera operation.

Features requiring external processing must be clearly identified.

---

# PART III — COMPLETE INDUSTRY FEATURE AUDIT

## 7. Benchmark manufacturers

Research current and historical still-photography features using official documentation for:

- Sony Alpha 7 series.
- Sony Alpha 7R series.
- Sony Alpha 9 series.
- Sony Alpha 1 series.
- Sony Imaging Edge.
- Sony PlayMemories Camera Apps.
- Nikon Z series.
- Canon EOS R series.
- Fujifilm X and GFX series.
- Panasonic Lumix S and G series.
- OM SYSTEM and Olympus.
- Pentax.
- Leica.
- Hasselblad.
- Phase One.
- Sigma cameras.
- Apple computational photography.
- Google computational photography.

Verify actual model names, release dates and capabilities.

Do not assume that an unreleased camera exists.

Review full manuals, help guides, specifications, firmware release notes and software documentation, not merely marketing summaries.

## 8. Benchmark professional software

Research relevant features from:

- Adobe Photoshop.
- Adobe Lightroom Classic.
- Capture One.
- DxO PhotoLab.
- Topaz Photo AI.
- Affinity Photo.
- ON1 Photo RAW.
- Luminar.
- Helicon Focus.
- Zerene Stacker.
- PTGui.
- Hugin.
- RawTherapee.
- darktable.
- Siril.
- DeepSkyStacker.
- PixInsight.
- Photo Mechanic.

Use these products as functional benchmarks.

Do not copy proprietary source code, models, assets or protected calibration data.

## 9. Master feature registry

Create a comprehensive machine-readable feature inventory.

For every discovered feature, record:

- Unique feature ID.
- Feature name.
- Description.
- Benchmark product.
- Official source URL.
- Source verification date.
- Existing implementation.
- Camera-side feasibility.
- External processing feasibility.
- Required hardware.
- Required software.
- Dependencies.
- Licensing requirements.
- Implementation complexity.
- Expected photographic value.
- Test requirements.
- Current status.
- Known limitations.
- Physical validation status.

Use these statuses:

- Existing and verified.
- Implemented and software-tested.
- Implemented and physically tested.
- Experimental.
- Planned.
- Blocked.
- Unsupported by hardware.
- Requires external processing.
- Requires physical validation.

Maintain FEATURE_MATRIX.json and FEATURE_MATRIX.md.

Do not mark features complete merely because a button or menu exists.

Audit for missing features periodically.

---

# PART IV — RAW SENSOR PROCESSING

## 10. RAW decoder

Implement or improve:

- Sony compressed ARW decoding.
- Sony uncompressed ARW decoding.
- Native sensor mosaic extraction.
- CFA identification.
- Sensor margin handling.
- Orientation metadata.
- Black-level extraction.
- White-level extraction.
- Per-channel calibration.
- Sensor saturation detection.
- RAW metadata extraction.
- Exposure metadata.
- Lens metadata.
- Embedded preview extraction.
- Decoder error handling.
- Corrupted-file detection.

Use LibRaw and rawpy as reference implementations.

Preserve the original sensor values.

Maintain separate representations for:

- Original sensor code values.
- Black-level-corrected RAW.
- Normalized CFA.
- Demosaiced linear RGB.
- Scene-linear color-managed RGB.
- Display-referred RGB.
- Exported output.

Avoid premature clipping, gamma correction, bit-depth reduction and repeated tone mapping.

## 11. Real-camera regression fixtures

Integrate:

- DSC00627.ARW.
- DSC00628.ARW.

Preserve the original files byte for byte.

Calculate and record their SHA-256 hashes.

Independently verify:

- RAW dimensions.
- Visible dimensions.
- CFA pattern.
- Compression.
- Bit-depth metadata.
- Black levels.
- White levels.
- Orientation.
- Exposure settings.
- Lens metadata.

Do not assume previously reported metadata is correct without checking.

These photographs were captured under different conditions and must not be treated as a controlled matched burst.

Create reproducible analyses for:

- Per-channel distributions.
- RAW histograms.
- Clipping.
- Noise estimates.
- Spatial noise.
- Edge detail.
- Sensor-defect candidates.
- Compression artifacts.
- Decoder consistency.
- Sensor-coordinate consistency.

Distinguish actual measurements from assumptions.

## 12. Sensor calibration

Implement:

- Persistent hot-pixel maps.
- Dead-pixel detection.
- Stuck-pixel detection.
- Dark-frame calibration.
- Flat-field calibration.
- Bias calibration where appropriate.
- Fixed-pattern noise compensation.
- Row noise correction.
- Column noise correction.
- Banding correction.
- Lens shading correction.
- Per-channel response calibration.
- Sensor nonuniformity correction.
- Exposure-dependent noise models.
- ISO-dependent noise models.
- Temperature-dependent calibration where reliable measurements exist.

Do not permanently classify a bright scene pixel as a sensor defect.

Require repeated observations under appropriate calibration conditions.

Maintain calibration versioning and provenance.

## 13. Advanced demosaicing

Investigate and benchmark:

- Bilinear interpolation as a reference.
- Malvar-He-Cutler.
- Adaptive homogeneity-directed methods.
- Edge-aware demosaicing.
- Directional interpolation.
- AMaZE or appropriately licensed alternatives.
- RCD.
- LMMSE.
- Joint demosaicing and denoising.
- Multiframe CFA reconstruction.
- Optional neural demosaicing.

Evaluate:

- Fine detail.
- False color.
- Moiré.
- Zipper artifacts.
- Edge quality.
- Color accuracy.
- Noise.
- Processing speed.

Select algorithms based on measured scene-dependent performance.

## 14. Noise reduction and detail restoration

Implement:

- Signal-dependent noise estimation.
- Poisson-Gaussian noise models.
- Luminance denoising.
- Chrominance denoising.
- Wavelet denoising.
- Frequency-domain denoising.
- Non-local means.
- BM3D or appropriate alternatives.
- Wiener filtering.
- Edge-preserving denoising.
- Multiscale denoising.
- Multiframe denoising.
- Optional AI denoising.
- Deblurring.
- Regularized deconvolution.
- Lens-aware sharpening.
- Adaptive texture preservation.

Prevent:

- Plastic-looking skin.
- Excessive smoothing.
- Artificial texture.
- Oversharpening.
- Halos.
- False color.
- Unnatural edges.

Scientific processing mode must not invent scene details.

---

# PART V — UNIVERSAL IMAGE REGISTRATION AND OVERLAY

## 15. Universal alignment engine

Create one shared Universal Image Registration and Overlay Engine.

All HDR, stacking, overlay, panorama and reconstruction systems should reuse it.

Support photographs captured:

- Without a tripod.
- From different positions.
- From different angles.
- At different focal lengths.
- At different exposures.
- At different focus distances.
- At different camera heights.
- In different orientations.
- At different times.
- With different cameras where supported.
- With partial scene overlap.

Support ARW, DNG, TIFF, PNG, JPEG, HEIF and other formats supported by the decoder.

## 16. Registration hierarchy

Implement and benchmark:

1. Orientation normalization.
2. Lens distortion correction.
3. Exposure-invariant feature extraction.
4. Integer translation.
5. Odd-pixel translation.
6. Subpixel translation.
7. Rotation.
8. Scale.
9. Similarity transformation.
10. Affine transformation.
11. Projective homography.
12. Local mesh deformation.
13. Dense optical flow.
14. Depth-aware reprojection.
15. Multiview 3D reconstruction.

Automatically select the simplest reliable transformation.

Do not introduce unnecessary geometric distortion.

## 17. Feature matching

Investigate:

- SIFT.
- ORB.
- AKAZE.
- Shi-Tomasi.
- Phase correlation.
- Enhanced correlation coefficient alignment.
- Lucas-Kanade.
- DIS optical flow.
- Farneback.
- SuperPoint.
- LightGlue.
- LoFTR.
- RAFT or efficient alternatives.

Implement:

- Robust feature correspondence.
- Mutual matching.
- Ratio tests.
- RANSAC.
- USAC.
- Forward-backward consistency.
- Outlier rejection.
- Spatial coverage assessment.
- Repeated-pattern detection.
- Low-texture detection.
- Match confidence estimation.

Prefer lightweight methods when their quality is comparable.

## 18. Parallax and depth-aware alignment

Support images taken from physically different locations.

Investigate:

- Camera intrinsic estimation.
- Camera pose estimation.
- Fundamental matrices.
- Essential matrices.
- Epipolar geometry.
- Bundle adjustment.
- Structure from motion.
- Multiview stereo.
- Monocular depth estimation.
- Plane segmentation.
- Layered depth.
- Local mesh warping.
- Depth-aware optical flow.
- Visibility testing.
- Occlusion-aware reprojection.

Evaluate COLMAP, OpenMVG and OpenCV.

Align foreground, middle-distance and background independently where appropriate.

Preserve the reference photograph's perspective.

Do not promise perfect reconstruction when viewpoint changes expose previously hidden surfaces.

Reject or mask unrecoverable regions.

## 19. Alignment diagnostics

Generate:

- Correspondence visualization.
- Alignment confidence maps.
- Overlap masks.
- Occlusion masks.
- Motion masks.
- Geometric residual maps.
- Per-pixel contribution counts.
- Depth confidence maps.
- Unrecoverable-region masks.
- Reference-frame preservation masks.

Allow inspection at full resolution.

## 20. Live-view Ghost Overlay

Implement live reference-image overlay where camera interfaces permit.

Support:

- Previous RAW photographs.
- Previous JPEG photographs.
- External reference images.
- Composition templates.
- Adjustable opacity.
- Edge overlays.
- Silhouette overlays.
- Difference overlays.
- Red/cyan alignment.
- Checkerboard comparisons.
- Split-screen comparisons.
- Flicker comparisons.
- Manual translation.
- Manual rotation.
- Manual scaling.
- Automatic alignment.
- Perspective correction.
- Horizon matching.
- Subject matching.
- Architecture alignment guides.

Provide reliable directional guidance:

- Move left or right.
- Move forward or backward.
- Tilt up or down.
- Rotate clockwise or counterclockwise.
- Adjust focal length.

Only provide instructions when pose estimation is sufficiently reliable.

Implement an external live-view version when camera-side functionality is unavailable.

## 21. Repeat photography

Support recreation of photographs captured months or years earlier.

Applications include:

- Travel photography.
- Portrait recreation.
- Construction progress.
- Architecture.
- Historical photographs.
- Seasonal comparisons.
- Environmental change.
- Before-and-after documentation.

Distinguish actual scene changes from misalignment.

Never warp away genuine construction progress or other real changes.

---

# PART VI — MULTIFRAME COMPUTATIONAL PHOTOGRAPHY

## 22. RAW burst fusion

Implement:

- Robust weighted averaging.
- Inverse-variance weighting.
- Exposure normalization.
- Temporal noise modeling.
- Motion-aware frame rejection.
- Outlier rejection.
- Saturation-aware weighting.
- Frequency-domain fusion.
- Wiener fusion.
- Confidence-weighted reconstruction.
- Reference-frame preservation.
- CFA-aware sampling.
- Occlusion-aware fusion.

Support configurable 2, 4, 8, 16, 32, 64 and 128-frame stacks where practical.

Reject frames that would reduce image quality.

Never mix incompatible CFA channels as identical sensor measurements.

## 23. Super-resolution

Support:

- Native-resolution output.
- Approximately 33 MP.
- 48 MP.
- 67 MP.
- 96 MP.
- 120 MP.
- 200 MP experimental.
- Larger mosaics where actual captured information supports them.

Implement:

- Natural handheld subpixel sampling.
- CFA-aware reconstruction.
- Shift estimation.
- Multiframe super-resolution.
- Local motion compensation.
- Regularized reconstruction.
- Texture preservation.
- Resolution-limit detection.
- Optional AI-assisted upscaling.

Clearly distinguish:

- Native resolution.
- Genuine reconstructed resolution.
- Interpolated resolution.
- AI-generated detail.

Do not claim that a larger output file necessarily contains more photographic information.

Do not manipulate physical IBIS hardware without a verified safe interface.

## 24. Computational HDR

Implement:

- Same-exposure HDR reconstruction.
- Exposure-bracketed HDR.
- Adaptive bracket recommendations.
- Radiometric calibration.
- Exposure-ratio estimation.
- Highlight recovery.
- Shadow reconstruction.
- Motion-aware deghosting.
- Local tone mapping.
- Global tone mapping.
- Natural contrast.
- Skin-tone protection.
- HDR display previews.
- Floating-point scene-linear processing.
- HDR panoramas.

Never claim recovery of information clipped in every source frame.

## 25. Computational night mode

Implement:

- Handheld night mode.
- Tripod night mode.
- Automatic scene-darkness assessment.
- Adaptive burst recommendations.
- Highlight protection.
- Motion detection.
- Camera shake detection.
- Automatic frame rejection.
- Artificial-light color preservation.
- Long-exposure merging.
- Shadow reconstruction.
- Light-trail accumulation.
- Night portrait processing.
- Night architecture processing.

Optimize for detailed nighttime city photographs.

## 26. Best-frame intelligence

Implement:

- Sharpness scoring.
- Motion blur detection.
- Focus accuracy scoring.
- Blink detection.
- Facial expression scoring.
- Pose selection.
- Subject visibility.
- Exposure quality.
- Highlight clipping.
- Noise assessment.
- Duplicate detection.
- Automatic best-frame selection.

Provide explainable rankings.

Do not use one universal aesthetic score as a substitute for objective image quality.

---

# PART VII — CREATIVE AND PROFESSIONAL COMPOSITING

## 27. Layer-based editor

Implement non-destructive:

- Layers.
- Layer groups.
- Layer opacity.
- Layer visibility.
- Layer locking.
- Layer duplication.
- Layer masks.
- Vector masks.
- Gradient masks.
- Luminosity masks.
- Color-range masks.
- Subject masks.
- Sky masks.
- Depth masks.
- Brush masks.
- Edge-aware masks.
- Mask refinement.
- Feathering.
- Transformations.
- Perspective adjustment.
- Mesh deformation.
- Undo and redo.
- Version history.

Support:

- Normal.
- Add.
- Average.
- Weighted average.
- Multiply.
- Screen.
- Overlay.
- Soft light.
- Hard light.
- Lighten.
- Darken.
- Difference.
- Exclusion.
- Hue.
- Saturation.
- Color.
- Luminosity.
- Median.
- Minimum.
- Maximum.

Perform scientific fusion in appropriate linear-light representations.

Keep artistic blending separate from scientific reconstruction.

## 28. Multiple exposure

Support:

- Double exposure.
- Multiple exposure.
- Existing photographs as source layers.
- Automatic gain adjustment.
- Manual gain adjustment.
- Bright-priority blending.
- Dark-priority blending.
- Exposure weighting.
- Subject-selective blending.
- Live preview where supported.

Preserve every original photograph.

## 29. Live Composite and Live Bulb

Implement progressive exposure accumulation for:

- Light painting.
- Vehicle light trails.
- Star trails.
- Night architecture.
- Fireworks photography.
- Long-exposure preview.

Maintain a base exposure for Live Composite and selectively accumulate appropriate brighter contributions.

For Live Bulb, implement progressive radiometric accumulation.

Provide clipping warnings and progressive previews where transfer speed permits.

## 30. Computational ND filters

Implement simulated:

- ND2.
- ND4.
- ND8.
- ND16.
- ND32.
- ND64.
- ND128.
- ND256.
- ND512.
- ND1024 experimental.

Use temporal exposure accumulation.

Implement graduated ND with:

- Adjustable strength.
- Adjustable angle.
- Adjustable transition.
- Hard transition.
- Soft transition.
- Reverse graduation.
- Horizon detection.
- Sky segmentation.

Clearly distinguish computational filters from optical filters.

Detect temporal gaps and motion aliasing.

## 31. Intelligent scene reconstruction

Implement:

- Crowd removal.
- Tourist removal.
- Moving-object removal.
- Traffic removal.
- Clean-plate reconstruction.
- Background reconstruction.
- Best-face compositing.
- Best-expression compositing.
- Reflection reduction where multiple observations support it.
- Time blending.
- Day-to-night blending.

Use actual captured observations.

Provide source contribution and confidence maps.

Do not silently invent missing content.

Optional generative filling must be separate, disabled by default and clearly labeled.

## 32. Panorama and gigapixel engine

Support:

- Horizontal panoramas.
- Vertical panoramas.
- Multirow panoramas.
- Spherical panoramas.
- 360-degree panoramas.
- Gigapixel mosaics.
- Telephoto mosaics.
- Architectural mosaics.
- HDR panoramas.
- Focus-stacked panoramas.
- Handheld panoramas.

Implement:

- Automatic ordering.
- Overlap graph construction.
- Camera pose optimization.
- Projection selection.
- Exposure compensation.
- Seam optimization.
- Multiband blending.
- Parallax-aware seam selection.
- Ghost suppression.
- Straight-line preservation.
- Automatic cropping.
- Tiled large-image processing.

Support rectilinear, cylindrical and spherical projections.

---

# PART VIII — FOCUS AND AI INTELLIGENCE

## 33. Focus stacking

Implement:

- Tripod focus stacking.
- Handheld focus stacking.
- Focus breathing correction.
- Magnification correction.
- Local sharpness estimation.
- Depth-aware fusion.
- Foreground halo suppression.
- Occlusion handling.
- Confidence maps.
- Macro stacking.
- Product photography stacking.
- Landscape stacking.
- Extended depth of field.

Provide guided manual focus sequences when automated focus control is unsupported.

## 34. AI recognition

Investigate local, appropriately licensed models for:

- Human detection.
- Face detection.
- Eye detection.
- Animal detection.
- Bird detection.
- Vehicle detection.
- Pose estimation.
- Subject tracking.
- Subject segmentation.
- Depth estimation.
- Scene classification.
- Blur detection.
- Focus confidence.
- Intelligent crop suggestions.
- White-balance assistance.
- Image-quality assessment.

Evaluate Core ML, MLX, ONNX Runtime, OpenCV and TensorFlow Lite where appropriate.

Avoid unnecessary model duplication.

## 35. Advanced autofocus assistance

Implement:

- Human eye focus assistance.
- Animal eye focus assistance.
- Bird focus assistance.
- Subject prioritization.
- Focus-point recommendations.
- Subject tracking guidance.
- Manual focus assistance.
- Adaptive focus peaking.
- Focus magnification.
- Focus confidence maps.
- Focus failure detection.
- Focus bracketing where supported.
- Automatic best-focused frame selection.

Distinguish external AI recognition from actual hardware autofocus control.

Do not claim hardware control without verifying the relevant interface.

## 36. Computational depth

Implement:

- Depth maps.
- Multiview depth estimation.
- Optional monocular depth estimation.
- Depth confidence.
- Depth-aware masks.
- Selective depth-of-field rendering.
- Computational bokeh.
- Foreground and background separation.
- Depth-aware local adjustments.

Clearly distinguish measured geometry from AI-estimated depth.

---

# PART IX — COLOR AND OPTICAL SCIENCE

## 37. Professional color pipeline

Implement:

- Camera-specific color matrices.
- White-balance calibration.
- Dual-illuminant profiles.
- Chromatic adaptation.
- Color checker calibration.
- ICC profiles.
- Gamut mapping.
- Hue-preserving highlight compression.
- Skin-tone protection.
- Smooth gradient rendering.
- Custom tone curves.
- Color-managed previews.
- Soft proofing.

Support:

- sRGB.
- Adobe RGB.
- Display P3.
- ProPhoto RGB.
- ACES-compatible workflows where appropriate.

Measure calibrated color error using Delta E 2000.

## 38. Film-inspired profiles

Create original, adjustable profiles for:

- Neutral documentary.
- Natural portrait.
- Editorial.
- Classic black and white.
- High-contrast black and white.
- Muted color.
- Warm cinematic.
- Cool cinematic.
- Landscape.
- Architecture.
- Night city.
- Vintage-inspired color.
- Natural HDR.

Support custom LUTs.

Do not copy proprietary manufacturer profiles without authorization.

## 39. Lens intelligence

Prioritize:

- Sony FE 24–70mm f/2.8 GM II.
- Sony FE 50mm f/1.8.

Implement:

- Distortion correction.
- Vignetting correction.
- Lateral chromatic aberration correction.
- Longitudinal chromatic aberration analysis.
- Focal-length-dependent sharpness.
- Aperture-dependent sharpness.
- Field curvature.
- Corner performance.
- Focus breathing.
- Diffraction analysis.
- Optimal aperture guidance.
- Lens-specific sharpening.
- Lens-specific calibration.

Investigate Lensfun and other properly licensed calibration databases.

Provide user-generated calibration procedures.

Do not invent calibration values.

---

# PART X — COMPLETE CAPTURE FEATURE EXPANSION

## 40. Exposure intelligence

Implement feasible versions of:

- Intelligent Auto ISO.
- Minimum shutter-speed recommendations.
- Highlight-weighted exposure guidance.
- Advanced metering.
- Exposure compensation guidance.
- Exposure lock.
- Exposure bracketing.
- ISO bracketing.
- White-balance bracketing.
- Flash bracketing.
- Focus bracketing.
- Exposure ramping.
- Scene-dependent exposure programs.
- Adaptive capture recommendations.

Warn about:

- Highlight clipping.
- Shadow underexposure.
- Camera shake.
- Subject motion.
- Insufficient depth of field.
- Diffraction.
- Excessive ISO.
- Incorrect focus.
- Flickering illumination.
- Insufficient storage.

## 41. Shooting modes

Provide verified or guided versions of:

- Portrait.
- Landscape.
- Architecture.
- Night city.
- Street.
- Sports.
- Wildlife.
- Macro.
- Product photography.
- Astrophotography.
- HDR.
- Maximum detail.
- Maximum dynamic range.
- Maximum color accuracy.
- Low-noise capture.
- Long exposure.
- Panorama.
- Focus stacking.
- Multiple exposure.
- Live Composite.
- Virtual ND.
- Repeat photography.

Each preset must explain its actual camera settings and processing behavior.

## 42. Advanced capture tools

Audit and implement feasible versions of:

- Intervalometer.
- Time-lapse.
- Exposure ramping.
- Bulb timer.
- Long-exposure scheduling.
- Custom self-timer.
- Motion-triggered capture.
- Event-triggered capture.
- Sound-triggered capture through supported external hardware.
- Lightning detection.
- Flicker detection.
- Anti-flicker guidance.
- Flash synchronization guidance.
- Electronic level.
- Horizon correction.
- Composition grids.
- Aspect-ratio previews.
- Focus magnification.
- Configurable focus peaking.
- Configurable zebra patterns.
- RGB histograms.
- RAW histograms.
- False-color exposure.
- Waveform monitoring.
- Vectorscope.
- Depth-of-field preview.
- Hyperfocal distance calculator.
- Subject-distance estimation.
- Stabilization guidance.
- Lens sharpness guidance.
- Custom button mapping where supported.
- Custom shooting profiles.
- Pre-capture where genuinely supported.
- Automatic image rating.
- Image protection.
- Metadata presets.
- Copyright metadata.
- Capture session organization.
- Remote capture.
- Remote preview.
- USB tethering.
- Wireless transfer.
- Automatic backups.
- File integrity verification.

Add additional still-photography features discovered during the manufacturer audit.

## 43. Flash photography

Investigate:

- Compatible flash detection.
- Manual flash guidance.
- TTL support where available.
- High-speed synchronization where supported.
- Flash exposure compensation.
- Rear-curtain synchronization.
- Bounce flash guidance.
- Ambient-to-flash balance.
- Guide-number calculations.
- Flash exposure bracketing.
- Multi-flash workflows.
- Flash white-balance correction.

Do not bypass physical flash synchronization limitations.

---

# PART XI — ASTROPHOTOGRAPHY

## 44. Astrophotography suite

Implement:

- Star detection.
- Star-field registration.
- Subpixel star alignment.
- Deep-sky stacking.
- Milky Way stacking.
- Dark-frame calibration.
- Flat-frame calibration.
- Bias calibration where appropriate.
- Hot-pixel rejection.
- Satellite-trail rejection.
- Meteor selection.
- Star-trail generation.
- Foreground and sky separation.
- Independent foreground and sky alignment.
- Sky-background gradient correction.
- Noise-aware stretching.
- Star color preservation.
- Exposure recommendations.

Investigate computational star tracking.

Do not claim that software can recover motion-blurred information absent from every source exposure.

---

# PART XII — PROFESSIONAL MACOS APPLICATION

## 45. Interface

Create a professional, original macOS companion application.

Prefer SwiftUI if compatible with the existing architecture.

Include:

- Camera dashboard.
- Capability dashboard.
- Live view where supported.
- Capture controls.
- Ghost Overlay.
- Image library.
- Processing workspace.
- Compositing workspace.
- RAW development.
- Before-and-after comparisons.
- Side-by-side comparisons.
- Split-view comparisons.
- 100%, 200% and higher magnification.
- RAW histograms.
- RGB histograms.
- Clipping maps.
- Noise maps.
- Sharpness maps.
- Motion maps.
- Depth maps.
- Alignment maps.
- Calibration tools.
- Processing queue.
- Batch editing.
- Export presets.
- Benchmark history.
- Diagnostics.
- Configuration.
- Update and rollback controls.

Use clear labels for experimental and unsupported features.

Do not expose nonfunctional controls as completed features.

## 46. Professional RAW development

Implement:

- Exposure.
- White balance.
- Tint.
- Highlights.
- Shadows.
- Whites.
- Blacks.
- Contrast.
- Tone curves.
- RGB curves.
- HSL.
- Color grading.
- Selective color.
- Vibrance.
- Saturation.
- Texture.
- Clarity.
- Dehazing.
- Sharpening.
- Deconvolution.
- Luminance denoising.
- Chrominance denoising.
- Optional AI denoising.
- Lens corrections.
- Perspective corrections.
- Local adjustments.
- Subject masks.
- Sky masks.
- Background masks.
- Depth masks.
- Healing.
- Dust-spot correction.
- Cropping.
- Rotation.
- Straightening.
- Soft proofing.
- Print preparation.
- Watermarking.
- Batch presets.

All edits must be non-destructive and reversible.

## 47. Image library and workflow

Implement:

- Folder import.
- SD card import.
- Automatic folder watching.
- Duplicate detection.
- File hash verification.
- Capture session grouping.
- Burst detection.
- Exposure bracket detection.
- Focus stack detection.
- Panorama grouping.
- Metadata indexing.
- Search.
- Ratings.
- Flags.
- Collections.
- Sidecar files.
- Processing history.
- Automatic backup.
- Storage management.
- Recovery after interruption.

Never overwrite original ARW files.

## 48. Export formats

Support appropriate versions of:

- JPEG.
- PNG.
- TIFF.
- 16-bit TIFF.
- Floating-point OpenEXR.
- HEIF where supported.
- DNG where interoperability is verified.
- Metadata sidecars.
- Layered project formats.
- Benchmark reports.

Preserve metadata and color profiles where applicable.

Test DNG compatibility in independent applications before claiming compatibility.

---

# PART XIII — PERFORMANCE AND ENGINEERING

## 49. Technology evaluation

Evaluate existing dependencies before introducing replacements.

Potential technologies:

- LibRaw.
- rawpy.
- NumPy.
- SciPy.
- OpenCV.
- C++.
- Rust where justified.
- Apple Metal.
- Accelerate.
- Core ML.
- MLX.
- ONNX Runtime.
- SQLite.
- SwiftUI.
- Little CMS.
- OpenColorIO.
- Lensfun.
- COLMAP.
- OpenMVG.
- Pytest.
- JUnit.

Select dependencies based on measured benefit, compatibility, licensing, maintenance and resource consumption.

Do not install every technology merely because it appears in this specification.

## 50. Performance optimization

Measure:

- RAW decoding speed.
- Alignment speed.
- Fusion speed.
- Processing throughput.
- CPU utilization.
- GPU utilization.
- Peak memory.
- Disk usage.
- Transfer latency.
- AI inference latency.
- Application startup.
- UI responsiveness.

Investigate:

- Vectorization.
- SIMD.
- GPU acceleration.
- Tiled processing.
- Streaming.
- Bounded caches.
- Parallel processing.
- Incremental processing.
- Low-resolution previews.
- Shared feature caches.
- Zero-copy operations where safe.
- Adaptive algorithm selection.

Profile before optimizing.

Maintain a reliable CPU fallback.

Do not sacrifice image quality silently for speed.

## 51. Reliability

Implement:

- Structured logging.
- Error classification.
- Automatic recovery.
- Interrupted-job recovery.
- Atomic writes.
- Configuration validation.
- Input validation.
- Corrupted-file handling.
- Memory limits.
- Storage limits.
- Processing cancellation.
- Transactional project state.
- Dependency locking.
- Reproducible builds.
- Backup verification.

Test invalid inputs and failure conditions.

Do not silently discard photographs.

---

# PART XIV — SCIENTIFIC QUALITY ASSURANCE

## 52. Quantitative benchmark framework

Measure:

- RAW RMS error.
- Mean absolute error.
- Signal-to-noise ratio.
- Noise power spectrum.
- Dynamic range under controlled conditions.
- Highlight clipping.
- Shadow residual error.
- MTF50.
- MTF10.
- Spatial resolution.
- Color accuracy.
- Delta E 2000.
- Chroma accuracy.
- Edge preservation.
- Texture preservation.
- False color.
- Moiré.
- Halos.
- Ghosting.
- Alignment residual.
- Geometric accuracy.
- Processing time.
- Peak memory.
- Determinism.

Use multiple metrics.

Do not optimize one metric at the expense of overall photographic quality.

## 53. Regression datasets

Create synthetic ground-truth and real-camera datasets covering:

- Identical images.
- Integer translation.
- Odd-pixel translation.
- Subpixel translation.
- Rotation.
- Scale.
- Affine transformations.
- Perspective changes.
- Parallax.
- Different focal lengths.
- Different exposures.
- Different white balances.
- Different focus distances.
- Partial overlap.
- Occlusion.
- Moving subjects.
- Repeated textures.
- Low-texture scenes.
- High-ISO noise.
- Sensor defects.
- Night photography.
- Portraits.
- Architecture.
- Foliage.
- Water.
- Traffic.
- Star fields.
- Different capture dates.
- Corrupted files.
- Interrupted processing.

Maintain fixture provenance and hashes.

## 54. Initial acceptance targets

Treat these as provisional engineering targets:

- Preserve all 21 reported Sprint 23 replay cases.
- Preserve previously validated Java and Python tests.
- Achieve median alignment error below 0.25 pixels on suitable controlled subpixel cases.
- Investigate at least 20% additional reconstruction RMS reduction where supported by the baseline.
- Preserve at least 95% of baseline MTF50 on controlled detail-preservation tests during denoising.
- Prevent invalid CFA channel mixing.
- Prevent unnecessary clipping.
- Prevent contributions from invalid or occluded regions.
- Reject unacceptable ghosting.
- Preserve original file hashes.
- Maintain deterministic builds where supported.
- Maintain reproducible benchmark results.

Report actual measured results.

Do not change tests merely to make failing implementations pass.

If a target proves inappropriate, document the reason and establish an evidence-based replacement.

## 55. Physical-camera test dataset

Create exact capture instructions for:

- Controlled low-ISO photographs.
- Controlled high-ISO photographs.
- Identical tripod bursts.
- Handheld bursts.
- Slight camera displacement.
- Large camera displacement.
- Camera rotation.
- Different camera heights.
- Different focal lengths.
- Foreground and background parallax.
- Moving subjects.
- Exposure brackets.
- Focus brackets.
- Night photographs.
- Color checker photographs.
- Lens calibration charts.
- Dark frames.
- Flat frames.

Include metadata requirements, capture settings and evaluation procedures.

---

# PART XV — HARDWARE COMPATIBILITY AND SAFETY

## 56. Camera interface verification

Research:

- Sony ILCE-7M2 official documentation.
- Firmware 4.01 documentation.
- Sony Imaging Edge.
- Sony Camera Remote SDK compatibility.
- Sony-PMCA-RE.
- OpenMemories.
- Existing verified camera APIs.
- USB communication.
- Wi-Fi communication.
- Live-view availability.
- Capture command availability.
- Focus command availability.
- Exposure control availability.

Do not assume a modern SDK supports this camera.

Create a capability probe using read-only operations first.

## 57. Hardware limitations

Do not claim that software alone can provide:

- A physically higher native sensor resolution.
- A global shutter.
- A faster physical sensor readout.
- Unsupported native burst rates.
- Additional physical autofocus points.
- Unsupported shutter speeds.
- Unsupported flash synchronization.
- Additional physical stabilization axes.
- Information never recorded by the sensor.

Develop computational alternatives where appropriate.

Label them accurately.

## 58. Safety requirements

Do not automatically:

- Flash firmware.
- Modify bootloaders.
- Write undocumented hardware-control registers.
- Disable electrical protection.
- Disable thermal protection.
- Disable mechanical safety protections.
- Install experimental APKs.
- Change persistent camera settings.
- Delete camera photographs.

Require explicit approval for experimental physical-camera operations.

Provide:

- Installation instructions.
- Compatibility checks.
- Backup instructions.
- Recovery instructions.
- Uninstallation instructions.
- Rollback procedures.
- Diagnostic logging.

Keep the camera application independently removable from official firmware.

---

# PART XVI — ADDITIONAL RESEARCH AND FUTURE CAPABILITIES

## 59. Advanced research backlog

Investigate after foundational functionality is stable:

- Joint alignment and reconstruction.
- Blind deconvolution.
- Spatially varying point-spread functions.
- Lens-specific restoration.
- Neural image restoration.
- Learned burst fusion.
- Self-supervised denoising.
- Bayesian reconstruction.
- Uncertainty-aware imaging.
- Multi-camera image fusion.
- Polarization-aware reconstruction from multiple captures.
- Reflection separation.
- Atmospheric haze correction.
- Heat-shimmer reduction.
- Turbulence mitigation.
- Lucky imaging.
- Atmospheric distortion compensation.
- Photometric stereo under controlled lighting.
- High-resolution texture reconstruction.
- Depth-aware rendering.
- 3D scene reconstruction.
- Novel-view synthesis as a separately labeled creative capability.

Prioritize scientifically defensible improvements.

Do not add experimental complexity without measurable benefit.

## 60. Research sources

Start with:

Sony official documentation:
https://www.sony.com/electronics/support

LibRaw:
https://github.com/LibRaw/LibRaw

rawpy:
https://github.com/letmaik/rawpy

Sony-PMCA-RE:
https://github.com/ma1co/Sony-PMCA-RE

OpenMemories:
https://github.com/ma1co/OpenMemories-Platform

OpenCV:
https://github.com/opencv/opencv

COLMAP:
https://github.com/colmap/colmap

LightGlue:
https://github.com/cvg/LightGlue

LoFTR:
https://github.com/zju3dv/LoFTR

Lensfun:
https://github.com/lensfun/lensfun

RawTherapee:
https://github.com/RawTherapee/RawTherapee

darktable:
https://github.com/darktable-org/darktable

Google Research:
https://research.google/

Hugin:
https://hugin.sourceforge.io/

OM SYSTEM:
https://omsystem.com/

Adobe Photoshop documentation:
https://helpx.adobe.com/photoshop/

Apple developer documentation:
https://developer.apple.com/documentation/

Verify current documentation, repository status and licenses.

Maintain source provenance for all significant engineering decisions.

---

# PART XVII — DEVELOPMENT ROADMAP

## 61. Execution order

Use the following initial roadmap.

Reorder work only when dependencies, benchmark results or existing implementation status justify it.

### Phase A — Foundation

- Sprint 24: Odd-pixel and subpixel alignment.
- Sprint 25: Rotation, scale and affine alignment.
- Sprint 26: Persistent sensor calibration.
- Sprint 27: Local motion-aware fusion.
- Sprint 28: Highlight and shadow reconstruction.
- Sprint 29: Detail-preserving denoising.
- Sprint 30: Real-camera regression infrastructure.

### Phase B — Universal alignment

- Sprint 31: Universal registration engine.
- Sprint 32: Perspective correction.
- Sprint 33: Partial-overlap registration.
- Sprint 34: Dense optical flow.
- Sprint 35: Parallax compensation.
- Sprint 36: Depth-aware registration.
- Sprint 37: Alignment confidence and provenance.
- Sprint 38: Ghost Overlay.

### Phase C — Computational image quality

- Sprint 39: Advanced demosaicing.
- Sprint 40: RAW burst fusion.
- Sprint 41: Multiframe super-resolution.
- Sprint 42: Computational HDR.
- Sprint 43: Night photography.
- Sprint 44: Advanced deblurring.
- Sprint 45: Lens calibration.
- Sprint 46: Professional color science.

### Phase D — Professional photography

- Sprint 47: Focus stacking.
- Sprint 48: Multiple exposure.
- Sprint 49: Live Composite and Live Bulb.
- Sprint 50: Virtual ND and graduated ND.
- Sprint 51: Panorama and gigapixel mosaics.
- Sprint 52: Crowd and object removal.
- Sprint 53: Time blending.
- Sprint 54: Astrophotography.
- Sprint 55: Repeat photography.

### Phase E — AI and capture intelligence

- Sprint 56: Image-quality assessment.
- Sprint 57: Subject recognition.
- Sprint 58: Focus assistance.
- Sprint 59: Exposure intelligence.
- Sprint 60: Capture presets.
- Sprint 61: Advanced capture sequencing.
- Sprint 62: Flash photography assistance.
- Sprint 63: Professional feature inventory completion.

### Phase F — Professional application

- Sprint 64: Remote camera integration.
- Sprint 65: Automatic file transfer.
- Sprint 66: macOS interface.
- Sprint 67: RAW development workspace.
- Sprint 68: Layer-based compositing.
- Sprint 69: Image library.
- Sprint 70: Batch processing.
- Sprint 71: Color-managed exports.
- Sprint 72: Automated processing workflows.

### Phase G — Optimization and release

- Sprint 73: GPU acceleration.
- Sprint 74: Memory optimization.
- Sprint 75: Performance optimization.
- Sprint 76: Comprehensive regression testing.
- Sprint 77: Failure recovery.
- Sprint 78: Security and dependency audit.
- Sprint 79: Physical-camera validation preparation.
- Sprint 80: Release candidate.

After Sprint 80, generate additional sprints based on measured limitations and remaining opportunities.

Sprint numbers are organizational identifiers, not promises about the number of sessions required.

Do not artificially delay improvements that can safely be completed earlier.

---

# PART XVIII — CHATGPT PLUS AND CODEX RESOURCE MANAGEMENT

## 62. Subscription constraints

I use ChatGPT Plus.

Optimize development for limited Codex usage and available local computing resources.

Do not assume unlimited tokens, unlimited cloud execution or unlimited background work.

Do not purchase additional credits or services without approval.

## 63. Context efficiency

Maintain a concise project architecture index.

Read only files relevant to the current task.

Avoid repeatedly:

- Reading the entire repository.
- Reprinting large source files.
- Rebuilding unchanged components.
- Regenerating unchanged documentation.
- Performing identical research.
- Repeating previously validated work.
- Producing unnecessarily verbose logs.
- Starting unnecessary parallel agents.

Use targeted file searches and incremental development.

## 64. Local execution

Use deterministic local scripts for:

- Unit tests.
- Regression tests.
- Benchmarks.
- File hashing.
- Build verification.
- Dependency checks.
- Static analysis.
- Formatting.
- Backups.
- Fixture generation.
- Report generation.

Avoid using AI calls for tasks that ordinary code can perform reliably.

Do not create a system that repeatedly calls Codex every 30 seconds.

Use automated local validation rather than waste subscription allowance on repetitive AI requests.

## 65. Model and dependency efficiency

Before downloading large AI models:

- Establish a measurable need.
- Verify licensing.
- Verify local compatibility.
- Estimate storage requirements.
- Estimate memory requirements.
- Benchmark smaller alternatives.
- Check whether an existing model can be reused.

Prefer local inference.

No paid external APIs or cloud GPU services without approval.

## 66. Development prioritization

Rank proposed work by:

- Expected image-quality benefit.
- Technical feasibility.
- Dependency importance.
- Existing implementation status.
- Engineering effort.
- Regression risk.
- Hardware requirements.
- Resource consumption.

Prioritize high-value improvements.

Do not spend excessive development effort on decorative interface changes before core image processing is stable.

---

# PART XIX — PROJECT MEMORY AND CHECKPOINTING

## 67. Persistent project files

Create or maintain:

AGENTS.md

PROJECT_STATE.json

ARCHITECTURE.md

REPOSITORY_INDEX.md

ROADMAP.md

MASTER_REQUIREMENTS.md

FEATURE_MATRIX.json

FEATURE_MATRIX.md

CAPABILITY_REGISTRY.json

BENCHMARK_BASELINE.json

BENCHMARK_HISTORY.json

RAW_FIXTURE_MANIFEST.json

TEST_MATRIX.md

DEPENDENCY_LOCK

KNOWN_ISSUES.md

HARDWARE_VALIDATION.md

RESEARCH_INDEX.md

NEXT_TASK.md

CHANGELOG.md

RELEASE_CHECKLIST.md

Do not overwrite useful existing documentation.

Merge and reconcile existing information.

## 68. Checkpoint contents

Every validated checkpoint must record:

- Sprint identifier.
- Git commit.
- Changed files.
- Implemented functionality.
- Tests executed.
- Actual test results.
- Actual benchmark results.
- Dependency changes.
- Known limitations.
- Open issues.
- Hardware-validation status.
- Exact next task.
- Build artifacts where applicable.
- Artifact hashes.

Keep checkpoints compact and reproducible.

Do not repeatedly duplicate large RAW fixtures in every ZIP archive.

Store fixture references and hashes.

## 69. Interrupted-session recovery

Design the project so a new Codex session can resume by reading:

1. AGENTS.md.
2. PROJECT_STATE.json.
3. NEXT_TASK.md.
4. Relevant source files.
5. Relevant benchmark records.

Do not require the entire conversation to be reconstructed.

Save progress frequently.

When execution stops because of resource limits, the latest completed checkpoint must remain usable.

Do not promise automatic resumption unless the execution environment actually supports it.

---

# PART XX — CONTINUOUS IMPROVEMENT AND COMPLETION

## 70. Engineering improvement loop

For every change:

1. Identify the limitation.
2. Establish a reproducible baseline.
3. Define a measurable success criterion.
4. Select the simplest suitable implementation.
5. Implement the improvement.
6. Run focused tests.
7. Measure results.
8. Compare against the baseline.
9. Correct or reject regressions.
10. Run appropriate integration tests.
11. Commit validated changes.
12. Update documentation.
13. Save the checkpoint.
14. Proceed to the next prioritized task.

Never claim improvement without evidence.

## 71. Definition of completion

A feature is complete only when:

- Implementation exists.
- Integration works.
- Interface is functional where applicable.
- Automated tests pass.
- Output quality is evaluated.
- Existing functionality is preserved.
- Limitations are documented.
- Licensing is verified.
- Source provenance is recorded.
- Hardware compatibility is verified or explicitly pending.
- Checkpoint is reproducible.

## 72. Release requirements

Before producing a production release:

- Run full regression tests.
- Verify real-camera fixtures.
- Verify source-file integrity.
- Verify deterministic builds.
- Audit dependencies.
- Audit unsupported features.
- Audit error handling.
- Audit original-image preservation.
- Audit processing quality.
- Audit hardware safety.
- Prepare installation instructions.
- Prepare rollback instructions.
- Prepare physical-camera validation instructions.
- Produce release notes.
- Produce a complete feature inventory.

Do not label a software-only build as physically validated.

## 73. Final execution directive

Begin immediately.

First locate the newest validated ALPHA UNLOCKED checkpoint.

Save this entire specification as MASTER_REQUIREMENTS.md.

Create or update AGENTS.md with concise permanent engineering instructions derived from this specification.

Reconcile all existing features against the master feature inventory.

Preserve all prior validated functionality.

Resume the highest-priority incomplete Sprint 24 objective.

Implement, test, benchmark, commit and checkpoint.

Continue through the prioritized backlog as available execution resources permit.

Do not merely return a development plan.

Do not restart from scratch.

Do not fabricate improvements.

Do not install anything on the physical camera without approval.

The ultimate objective is to extract the maximum scientifically defensible photographic performance from my Sony a7 II while building a professional computational photography platform that continues improving over time.

## 74. Conservative USB tether capture

- Maintain one native USB camera session for a bounded sequential capture run; pre-shutter setup retries must be bounded.
- Require explicit live activation, manual-focus and RAW-only confirmation, and a maximum of five shutter attempts per run.
- Never blindly retry a shutter after an ambiguous result; stop and preserve the unresolved checkpoint.
- Stage received RAW bytes, verify the received-payload SHA-256 and local decode geometry, and publish without overwriting.
- Retry only the same known remote object within the existing session; never request replacement exposures automatically.
- Start simulated and physically unverified; preserve factory protections, never invoke camera deletion, and maintain a minimum ten-second nominal cadence with a two-second post-transfer floor.

## 75. USB capture reliability hardening

- Use documented read-only gphoto2 calls to discover Sony USB capability without writing camera settings.
- Distinguish connection, busy readiness, transfer failure and uncertain shutter states.
- Bound setup and transfer attempts, check a session deadline before shutters and document uninterruptible native calls.
- Validate capture journals and published file hashes and allow only verified local publication recovery.
- Serialize native camera runs and never automatically repeat a shutter after an ambiguous result.
- Reject stale simulated preview evidence and keep simulated controls separate from physical capability claims.


END OF MASTER SPECIFICATION.