"""Host contract tests for remaining M021-M023 calibration contracts."""
import numpy as np
import pytest

import omega_calibration_contracts as occ


def test_m021_black_linearity_and_metadata():
    ob = np.array([[512.0, 512.0], [520.0, 520.0], [512.0, 512.0]])
    offs = occ.estimate_row_ob_offsets(ob)
    assert abs(offs[1] - 8.0) < 1e-6

    drift = occ.black_drift_summary([0.1, 1.0, 10.0], [100, 100, 100], [512.0, 512.5, 514.0])
    assert drift["drift_span_dn"] == pytest.approx(2.0)

    mosaic = np.full((8, 8), 1000, dtype=np.uint16)
    mosaic[0, 0] = 16383
    sat = occ.phase_saturation_stats(mosaic, white=16383)
    assert sat["R"]["sat_fraction"] > 0.0 and sat["B"]["sat_fraction"] == 0.0
    assert occ.clipped_missing_mask(mosaic, white=16383)[0, 0]

    lin = occ.linearity_residual_flags([1.0, 2.0, 4.0], [100.0, 200.0, 300.0], max_rel_err=0.05)
    assert lin["nonlinear_flags"][2] is True

    meta = occ.calibration_metadata_record("SN123", "4.01", 100, 1.0 / 250.0, temp_c=24.0)
    assert meta["physical_verified"] is False and meta["firmware"] == "4.01"

    neut = occ.dark_neutrality_and_highlight_color([512.0, 512.2, 511.9], [10000.0, 10050.0, 9980.0])
    assert neut["dark_neutral_ok"] and neut["highlight_color_ok"]


def test_m022_m023_noise_correlation_and_stability():
    a = np.full((8, 8), 2000, dtype=np.uint16)
    b = np.full((8, 8), 2002, dtype=np.uint16)
    assert occ.validate_flat_pair_match(a, b, white=16383)
    assert not occ.validate_flat_pair_match(a, np.full((8, 8), 16383, dtype=np.uint16), white=16383)

    ci = occ.parameter_confidence_band([10.0, 10.2, 9.8, 10.1])
    assert ci["low"] < ci["mean"] < ci["high"]

    rng = np.random.default_rng(1)
    x = rng.normal(size=(16, 16))
    assert occ.temporal_lag1_correlation(x, x) == pytest.approx(1.0)
    assert abs(occ.temporal_lag1_correlation(x, -x) + 1.0) < 1e-6

    rc = occ.row_col_correlated_variance(np.repeat(np.arange(8)[:, None], 8, axis=1).astype(float))
    assert rc["row_var"] > rc["col_var"]

    ce = occ.compression_error_variance(x, x + 0.5)
    assert ce["bias_dn"] == pytest.approx(0.5) and ce["var_dn2"] == pytest.approx(0.0)

    w = occ.shot_read_inverse_variance_weights([0.0, 100.0], read_var=10.0, shot_gain=1.0)
    assert w[0] > w[1]
    assert occ.propagate_calibration_uncertainty_weight(1.0, 0.5) == pytest.approx(0.8)

    assert occ.defect_stability_jaccard([True, True, False], [True, False, True]) == pytest.approx(1.0 / 3.0)
    assert occ.defect_stability_jaccard([False, False], [False, False]) == pytest.approx(1.0)
