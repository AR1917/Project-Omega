"""Host contract tests for M031-M040 (omega_capture_restore.py)."""
import numpy as np
import pytest

import omega_capture_restore as ocr


def test_m031_m032_m033_motion_and_deblur():
    assert ocr.motion_budget_ok(100.0, 1.0 / 250.0, max_blur_px=0.5)
    assert not ocr.motion_budget_ok(500.0, 1.0 / 250.0, max_blur_px=0.5)
    assert ocr.stable_capture_window([5.0, 0.4, 0.2, 0.3], max_motion_px=1.0, required_samples=3)
    assert not ocr.stable_capture_window([0.1, 0.2, 2.0], max_motion_px=1.0, required_samples=3)

    # Vertical edges => dominant gradient is X => blur axis is ~90 deg
    img = np.zeros((32, 32))
    img[:, 16:] = 100.0
    ang = ocr.estimate_blur_orientation_deg(img)
    assert 80.0 <= ang <= 100.0
    assert ocr.should_fallback_to_anchor(12.0, max_deblur_px=8.0)
    assert not ocr.should_fallback_to_anchor(3.0, max_deblur_px=8.0)


def test_m034_m035_m036_rolling_snr_and_patches():
    fit = ocr.fit_row_shift_profile([0, 10, 20, 30], [0.0, 1.0, 2.0, 3.0])
    assert abs(fit["slope_px_per_row"] - 0.1) < 1e-6 and fit["residual_rms_px"] < 1e-6
    assert ocr.row_warp_fold_safe([0.0, 0.2, 0.4], max_slope_px_per_row=0.5)
    assert not ocr.row_warp_fold_safe([0.0, 2.0, 0.0], max_slope_px_per_row=0.5)
    assert ocr.global_vs_row_holdout_gain(0.4, 0.1, min_improvement_px=0.05)
    assert not ocr.global_vs_row_holdout_gain(0.2, 0.18, min_improvement_px=0.05)

    snr = ocr.empirical_vs_theoretical_snr_gain(10.0, 5.0, 4.0)
    assert snr["empirical_gain"] == pytest.approx(2.0) and snr["efficiency"] == pytest.approx(1.0)

    rng = np.random.default_rng(7)
    p0 = np.full((8, 8), 100.0)
    p_sim = p0 + rng.normal(0.0, 2.0, (8, 8))
    p_diff = np.full((8, 8), 200.0)
    assert ocr.noise_normalized_patch_distance(p0, p_sim, 2.0) < 1.0
    assert ocr.select_similar_patches_safe(p0, [p_sim, p_diff], 2.0, max_dist=1.5) == [0]


def test_m038_m039_m040_fpn_and_hdr():
    flat = np.full((16, 16), 1000.0)
    flat[:, 3] += 25.0
    offs = ocr.fit_column_offsets_robust(flat, white=16383.0)
    assert abs(offs[3] - 25.0) < 1e-6
    assert ocr.band_noise_spectrum_ratio(np.array([10.0, -10.0]), np.array([2.0, -2.0])) == pytest.approx(0.2)

    mosaic = np.full((8, 8), 1000, dtype=np.uint16)
    mosaic[0, 0] = 16383
    risk = ocr.channel_clipping_risk(mosaic, white=16383)
    assert risk["R"] > 0.0 and risk["B"] == 0.0
    assert ocr.recommend_hdr_bracket_ev(0.02, 0.4) == [-2.0, 0.0, 2.0]
    assert ocr.recommend_hdr_bracket_ev(0.0, 0.0) == [0.0]

    ref = np.full((16, 16), 100.0)
    ref[:, 8:] = 400.0
    # Pure exposure scaling (x2) must not trigger motion mask
    assert not np.any(ocr.exposure_invariant_motion_mask(ref, ref * 2.0))
    fused = ref.copy()
    fused[:, 8] = 900.0
    assert np.any(ocr.halo_transition_risk(fused, ref, edge_thresh=100.0, overshoot_thresh=100.0))
