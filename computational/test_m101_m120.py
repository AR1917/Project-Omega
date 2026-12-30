"""Host contract tests for M101-M120 (omega_omniview.py)."""
import numpy as np
import pytest

import omega_omniview as oov


def test_m101_to_m105_geometry():
    assert oov.filter_ratio_matches([0.4, 0.9], [1.0, 1.0], ratio=0.75).tolist() == [True, False]
    assert oov.wide_baseline_inlier_ratio([True, True, False, True]) == pytest.approx(0.75)

    assert oov.validate_rotation_matrix(np.eye(3))
    assert not oov.validate_rotation_matrix(np.diag([-1.0, 1.0, 1.0]))
    assert oov.sampson_error_ok([0.2, 0.5, 1.0], max_p95_px=2.0)
    assert not oov.sampson_error_ok([0.2, 0.5, 5.0], max_p95_px=2.0)

    assert abs(oov.triangulation_angle_deg([1, 0, 0], [0, 1, 0]) - 90.0) < 1e-6
    assert oov.depth_positive_fraction([1.0, 2.0, -1.0, 4.0]) == pytest.approx(0.75)
    assert oov.z_buffer_visibility_mask([10.0, 10.0], [10.1, 15.0]).tolist() == [True, False]
    assert oov.cross_distance_scale_ratio_ok(2.0, 4.0, max_ratio=2.5)
    assert not oov.cross_distance_scale_ratio_ok(1.0, 4.0, max_ratio=2.5)


def test_m106_to_m119_radiometry_atlas_and_guards():
    assert oov.surface_observation_confidence(4, 0.8) == pytest.approx(0.8)
    assert oov.surface_observation_confidence(1, 0.8, min_views=2) == 0.0
    assert oov.specular_outlier_mask([100.0, 101.0, 99.0, 100.0, 500.0])[-1]
    assert np.allclose(oov.normalize_multiview_exposure([100.0, 200.0], [1.0, 2.0]), [100.0, 100.0])

    assert oov.atlas_texel_utilization([[True, False], [True, True]]) == pytest.approx(0.75)
    assert not oov.virtual_view_export_allowed(opt_in=False, pose_valid=True, support_fraction=0.9)
    assert oov.virtual_view_export_allowed(opt_in=True, pose_valid=True, support_fraction=0.9)
    assert oov.azimuth_coverage_fraction([0, 90, 180, 270], bins=4) == pytest.approx(1.0)

    prov = oov.multiview_layer_provenance(["a" * 64])
    assert prov["physical_verified"] is False and prov["schema"] == 1
    assert oov.combine_view_confidence([0.5, 0.8]) == pytest.approx(0.4)
    assert oov.manhattan_axis_alignment_error_deg(92.0) == pytest.approx(2.0)
    assert oov.protect_dynamic_subjects([9, 9], [1, 1], [False, True]).tolist() == [9, 1]
    stats = oov.multiview_reprojection_stats([0.1, 0.2, 0.3, 0.4])
    assert stats["max_px"] == pytest.approx(0.4)
