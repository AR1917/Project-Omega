"""Tests for computational/benchmark_handheld_registration.py."""
from benchmark_handheld_registration import run


def test_handheld_registration_holdout_benchmark():
    rep = run()
    assert rep["physical_verified"] is False
    assert rep["similarity"]["bounds_ok"] is True
    assert abs(rep["similarity"]["angle_deg"] - 3.5) < 1e-6
    assert rep["tiled_registration"]["clean_safe_fraction"] >= 0.5
    assert rep["tiled_registration"]["parallax_center_flagged"] is True
    assert rep["tiled_registration"]["parallax_center_excluded"] is True
    assert rep["model_selection"]["selected"] == "similarity"
    assert rep["model_selection"]["identity_homography_ok"] is True
    assert rep["sampling_diversity"]["qualified_mode"] == "48mp_candidate"
