"""Host contract tests for M003-M020 (OMG-HH-0021..0200)."""
import numpy as np
import pytest

import omega_geometry as og
import omega_sampling as osamp
import omega_fusion as ofus


def test_m003_to_m010_geometry():
    rng = np.random.default_rng(123)
    ref = rng.normal(100.0, 20.0, (128, 128)).astype(np.float32)
    src = np.roll(np.roll(ref, 2, axis=0), -3, axis=1)

    # M003
    fb = og.forward_backward_translation_error(ref, src)
    assert fb is not None and fb["fb_error_px"] < 0.25
    assert og.translation_confidence(0.8, 0.05) > 0.5
    assert og.translation_confidence(float("nan"), 0.05) == 0.0

    # M004
    ang = np.radians(5.0)
    sim = np.array([[1.02 * np.cos(ang), -1.02 * np.sin(ang), 3.0],
                    [1.02 * np.sin(ang), 1.02 * np.cos(ang), -2.0]])
    info = og.decompose_similarity(sim)
    assert abs(info["scale"] - 1.02) < 1e-6 and abs(info["angle_deg"] - 5.0) < 1e-6
    assert og.validate_similarity_bounds(sim)
    assert not og.validate_similarity_bounds(np.diag([-1.0, 1.0, 1.0]))

    # M005
    assert og.validate_homography(np.eye(3), (100, 100))
    assert not og.validate_homography(np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, -0.05, 1.0]]), (100, 100))
    assert og.select_simplest_model({
        "translation": {"holdout_rms_px": 0.4, "valid": True},
        "similarity": {"holdout_rms_px": 0.15, "valid": True},
        "homography": {"holdout_rms_px": 0.05, "valid": True},
    }) == "similarity"

    # M006 / M007
    shifts, resp = og.tiled_shift_field(ref, src, tile_size=64)
    assert shifts.shape == (2, 2, 2) and resp.shape == (2, 2)
    synth_shifts = np.zeros((3, 3, 2))
    synth_shifts[1, 1] = (4.0, 0.0)
    assert og.detect_parallax_discontinuities(synth_shifts, jump_px=1.5)[1, 1]
    assert not og.parallax_safe_mask(synth_shifts, max_mad_px=1.0, jump_px=1.5)[1, 1]

    # M008
    moved = ref.copy()
    moved[10:20, 10:20] += 100.0
    mm = og.segment_motion_mask(ref, moved, noise_dn=6.0, k_sigma=4.0)
    rep = og.motion_coverage_report(mm)
    assert rep["moving_pixels"] == 100 and 0.0 < rep["moving_fraction"] < 0.05

    # M009
    ov = og.compute_overlap_mask((64, 64), np.eye(3), (64, 64))
    overall, border = og.framing_retention_score(ov)
    assert overall == 1.0 and border == 1.0

    # M010
    fit = og.fit_radiometric_gain_offset(ref * 1.1 + 5.0, ref, white=16383.0)
    assert fit is not None and abs(fit["gain"] - 1.1) < 1e-3 and abs(fit["offset"] - 5.0) < 0.5
    matched = og.apply_radiometric_match(np.array([100.0, 16383.0]), 1.1, 5.0, white=16383.0)
    assert matched[1] == 16383.0
    assert og.aperture_compatible(5.6, 5.6) and not og.aperture_compatible(2.8, 5.6)


def test_m011_m012_m016_sampling():
    shifts_diverse = [(0.0, 0.0), (0.0, 0.5), (0.5, 0.0), (0.5, 0.5)]
    hist = osamp.phase_occupancy_histogram(shifts_diverse, bins=4)
    assert int(hist.sum()) == 4 and np.count_nonzero(hist) == 4
    assert osamp.effective_sample_count([1.0, 1.0, 1.0, 1.0]) == pytest.approx(4.0)
    assert len(osamp.deduplicate_shifts([(0.0, 0.0), (0.01, 0.01), (0.5, 0.5)])) == 2
    assert osamp.aliasing_risk_score([(0.0, 0.0)]) > osamp.aliasing_risk_score(shifts_diverse)
    assert osamp.qualify_resolution_mode(shifts_diverse) == "48mp_candidate"
    assert osamp.qualify_resolution_mode([(0.0, 0.0)]) == "24mp_native"
    assert len(osamp.missing_offset_directions([(0.0, 0.0)])) == 3

    k = osamp.area_psf_kernel(1.0)
    assert np.isclose(k.sum(), 1.0)
    mosaic = np.full((8, 8), 1000, dtype=np.uint16)
    norm = osamp.channel_black_white_normalize(mosaic, [500] * 4, [1500] * 4)
    assert np.allclose(norm, 0.5)

    mat = np.array([[2.0, -1.0], [0.5, 3.0]])
    chk = osamp.adjoint_inner_product_check(lambda x: mat @ x, lambda y: mat.T @ y, (2,), (2,))
    assert chk["passed"]

    assert osamp.effective_nyquist_bound(4.0) == pytest.approx(1.0)
    assert not osamp.detect_oversharpen_ringing(np.array([0.0, 1.0]), np.array([0.0, 1.0]))["flagged"]
    assert osamp.detect_oversharpen_ringing(np.array([-0.5, 1.5]), np.array([0.0, 1.0]))["flagged"]
    assert osamp.tile_resolution_confidence(4.0, 0.05, 0.2) > 0.5
    assert osamp.verified_mode_coverage([0.8, 0.2, 0.9, 0.1]) == pytest.approx(0.5)


def test_m013_to_m020_fusion():
    assert ofus.latent_grid_shape((4000, 6000), 1.414) == (5656, 8484)
    assert ofus.latent_grid_shape((4000, 6000), 2.0) == (8000, 12000)
    assert np.all(ofus.enforce_nonnegative_radiance([-1.0, 5.0]) == [0.0, 5.0])
    assert ofus.well_conditioned_support_mask([0, 1, 2, 4]).tolist() == [False, False, True, True]

    assert ofus.charbonnier_weight([0.0, 10.0], 2.0)[0] > ofus.charbonnier_weight([0.0, 10.0], 2.0)[1]
    assert ofus.huber_weight([0.0, 20.0], 2.0)[0] == 1.0
    assert ofus.blank_chart_hallucination_rms(np.full((8, 8), 100.0)) == 0.0

    bw = ofus.band_uncertainty_weights([0.0, 0.5, 1.5], [1.0, 1.0, 1.0])
    assert np.allclose(bw, [1.0, 0.5, 0.0])
    assert ofus.per_band_fusion_report([bw])["band_0"] == pytest.approx(0.5)

    mosaic = np.full((16, 16), 2000, dtype=np.uint16)
    mosaic[4, 4] = 16383
    rgb = ofus.edge_directed_demosaic(mosaic, white=16383)
    assert rgb.shape == (16, 16, 3) and rgb[4, 4, 0] == 16383
    assert ofus.color_sampling_density((16, 16))["G"] == 128
    assert ofus.joint_cfa_reprojection_residual(rgb, mosaic) == 0.0
    assert ofus.ill_conditioned_fallback(np.array([9.0, 9.0]), np.array([1.0, 1.0]), [True, False]).tolist() == [9.0, 1.0]

    w = ofus.motion_masked_weights([1.0, 1.0, 1.0], [False, True, False], [False, False, True])
    assert w.tolist() == [1.0, 0.0, 0.0]
    assert ofus.select_moving_object_source([10.0, 50.0, 100.0], [True, True, False]) == 1

    assert ofus.estimate_working_set_bytes((4000, 6000), 4) > 0
    assert ofus.tile_halo_radius(2.5, 1.0) >= 6
    cache = ofus.BoundedLRUCache(max_items=2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    cache.put("c", 3)
    assert cache.get("b") is None and cache.get("a") == 1 and cache.get("c") == 3
    cont = ofus.tile_boundary_continuity(np.ones((4, 4)), np.zeros((4, 4)), np.eye(4, dtype=bool))
    assert cont["seam_max_dn"] == 1.0 and cont["seam_rms_dn"] == 1.0
