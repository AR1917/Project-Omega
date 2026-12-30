"""Host contract tests for M041-M060 (omega_scene_modes.py)."""
import numpy as np
import pytest

import omega_scene_modes as osm


def test_m041_exposure_fusion():
    dark = np.full((16, 16, 3), 0.1)
    mid = np.full((16, 16, 3), 0.5)
    mid[:, 8:] = 0.8
    fused = osm.exposure_fusion_blend([dark, mid])
    assert fused.shape == mid.shape and np.isfinite(fused).all()
    assert 0.0 <= fused.min() and fused.max() <= 1.0


def test_m044_m045_m046_focus_and_joint_gate():
    blur = np.full((32, 32), 100.0, dtype=np.float32)
    sharp = blur.copy()
    sharp[8:24, 8:24] = np.tile(np.array([0.0, 0.0, 200.0, 200.0], dtype=np.float32), (16, 4))
    comp, labels = osm.composite_focus_stack([blur, sharp], smooth_ksize=3)
    assert comp.shape == blur.shape and int((labels[10:22, 10:22] == 1).sum()) > 50

    assert osm.joint_mode_support_gate(True, True, True) == "joint_focus_hdr_sr"
    assert osm.joint_mode_support_gate(False, True, False) == "hdr_merge"
    assert osm.joint_mode_support_gate(False, False, False) == "reference_only"


def test_m052_m055_m056_m057_m060_scene_modes():
    plan = osm.night_burst_plan(50.0, 0.2, max_shutter_sec=0.25, max_frames=16)
    assert plan["shutter_sec"] == pytest.approx(0.02) and plan["frames"] == 10

    assert osm.rectilinear_edge_continuity_ok([0.1, 0.2, 0.3], max_p95_px=0.5)
    assert not osm.rectilinear_edge_continuity_ok([0.1, 0.2, 1.5], max_p95_px=0.5)

    g = np.zeros((16, 16))
    g[:, 8:] = 100.0
    assert osm.foliage_texture_retention_ratio(g, g) == pytest.approx(1.0)

    skin = np.full((16, 16), 0.5)
    assert np.all(osm.portrait_skin_protect_mask(skin))

    assert osm.nd_effective_exposure_sec([1.0, 2.0, 3.0], [True, False, True]) == pytest.approx(4.0)
