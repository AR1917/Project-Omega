"""Host contract tests for M024-M030 (OMG-HH-0231..0300)."""
import numpy as np
import pytest

import omega_optics as oo


def test_m024_raw_decoder_integrity():
    assert oo.check_row_strides(6024, 4024, 6024, 6024 * 4024 * 2)
    assert not oo.check_row_strides(6024, 4024, 6000, 6024 * 4024 * 2)
    assert not oo.check_row_strides(6024, 4024, 6024, 100)
    assert oo.validate_phase_black_white([512] * 4, [16383] * 4)
    assert not oo.validate_phase_black_white([512, float("nan"), 512, 512], [16383] * 4)
    assert oo.fuzz_raw_header_length(1024, 128, 256, 512)
    assert not oo.fuzz_raw_header_length(500, 128, 256, 512)
    crop = oo.distinguish_raw_crop_dimensions((4024, 6024), (12, 12, 4000, 6000))
    assert crop["valid"] and crop["parity_yx"] == (0, 0)
    assert not oo.distinguish_raw_crop_dimensions((4024, 6024), (100, 0, 4000, 6000))["valid"]
    assert oo.supported_compression_variant("sony_compressed_14bit")
    assert not oo.supported_compression_variant("unknown_codec")


def test_m025_m026_psf_and_deconvolution():
    esf = 1.0 / (1.0 + np.exp(-np.linspace(-6, 6, 32)))
    lsf = oo.estimate_lsf_from_esf(esf)
    assert np.isclose(lsf.sum(), 1.0) and np.all(lsf >= 0.0)
    assert oo.validate_psf_holdout_mtf([0.8, 0.5], [0.79, 0.52])["accepted"]
    assert not oo.validate_psf_holdout_mtf([0.8, 0.5], [0.6, 0.2])["accepted"]

    img = np.full((32, 32), 500.0)
    img[12:20, 12:20] = 2000.0
    img[16, 16] = 16383.0
    psf = np.array([[0.05, 0.1, 0.05], [0.1, 0.4, 0.1], [0.05, 0.1, 0.05]])
    dec = oo.regularized_wiener_deconv(img, psf, reg=0.02, max_gain=3.0, white=16383.0)
    assert dec.shape == img.shape and np.isfinite(dec).all() and dec[16, 16] == 16383.0
    assert oo.reject_uncorroborated_deconv(1.2, 1.05, 0.02)
    assert not oo.reject_uncorroborated_deconv(1.2, 0.98, 0.02)
    assert not oo.reject_uncorroborated_deconv(1.2, 1.05, 0.20)


def test_m027_to_m030_optics_and_breathing():
    pts = np.array([[0.0, 0.0], [0.5, 0.0], [0.0, 0.5]])
    out = oo.brown_conrady_distort_points(pts, k1=-0.1)
    assert np.allclose(out[0], [0.0, 0.0]) and abs(out[1, 0]) < 0.5
    assert oo.validate_lens_profile("FE24-70GM2", "FE24-70GM2", focal_mm=50.0, cal_focal_range=(24.0, 70.0))
    assert not oo.validate_lens_profile("FE24-70GM2", "FE50F18", focal_mm=50.0, cal_focal_range=(24.0, 70.0))

    fit_ca = oo.fit_lateral_ca_radial([0.0, 0.5, 1.0], [0.0, 0.4, 0.8])
    assert fit_ca is not None and abs(fit_ca["radial_scale"] - 0.8) < 1e-6
    assert oo.chroma_rms_reduction_ok(9.17, 3.81)
    assert not oo.chroma_rms_reduction_ok(3.81, 5.0)

    y, x = np.indices((64, 64), dtype=np.float64)
    r2 = ((y - 31.5) ** 2 + (x - 31.5) ** 2) / (31.5 ** 2 + 31.5 ** 2)
    flat = 8000.0 * (1.0 - 0.3 * r2)
    poly = oo.fit_vignetting_radial_poly(flat, white=16383.0)
    assert -0.35 < poly["c1"] < -0.25
    corr, var_scale = oo.apply_vignetting_with_variance_cap(flat, poly["c1"], poly["c2"], max_gain=2.5)
    assert corr.shape == flat.shape and np.all(var_scale >= 1.0) and np.all(var_scale <= 6.25)

    bfit = oo.fit_focus_breathing_scale([0, 1, 2, 3], [1.0, 1.01, 1.02, 1.03])
    assert abs(bfit["slope"] - 0.01) < 1e-6 and oo.validate_breathing_residual(bfit["residual_rms"])
    assert not oo.validate_breathing_residual(0.05)
