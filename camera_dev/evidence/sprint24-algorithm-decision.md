# Sprint 24 reconstruction decision

The existing independent-phase bilinear fusion has 1.47% coverage on the analytic detailed scene and worsens RAW RMS. Its rejection maps show that interpolated high-frequency sample disagreement and interpolation variation dominate. Simply relaxing either guard would allow known interpolated detail to enter the output.

An experimental phase-safe low-band method now resamples only matching CFA phases, compares Gaussian low bands, and adds a bounded low-band correction to the unchanged reference detail. Its confidence is zero at borders, saturation and large low-band disagreement. It is not selected for camera output yet.

Across five separate held-out noise seeds on the same synthetic scene, mean RAW RMS was 6.010 DN single-frame, 6.040 DN conservative fusion, and 5.979 DN low-band fusion. Mean MTF50 was 0.184118 versus 0.184242 cycles/pixel for single versus low-band, and false-chroma RMS was 6.416 versus 6.263 DN. The injected high-disagreement motion center received zero source weight and remained byte-identical to the reference. The low-band candidate accepted 92.4% of this scene, but this is not a universal coverage claim.

These data support further evaluation of the low-band architecture, not automatic deployment. The scene lacks a measured optical PSF, calibrated shot noise, camera color response, optical flow, real motion and real matched RAW bursts. The improvement is small and requires independent scenes, multiple transformations, exposure tests and physical validation. Until those gates pass, keep the conservative path as the default.
