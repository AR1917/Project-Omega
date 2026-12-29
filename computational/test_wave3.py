import numpy as np

from geometry_advanced import estimate_edge_angle_deg, triangle_signed_area
from omega_pipeline import run_mosaic_pipeline
from raw_wave3 import (
    merge_hdr_deghosted,
    reconstruct_auto_noise,
    reconstruct_clipped_highlights,
    suppress_green_fringing,
    suppress_moire_cfa,
)


def test_raw_wave3_and_pipeline_presets(tmp_path):
    rng = np.random.default_rng(31)
    base = np.full((64, 80), 2000.0)
    f0 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)

    out, sigma = reconstruct_auto_noise((f0, f1), ((0, 0), (0, 0)), white=16383)
    assert 3.0 < sigma < 12.0
    assert np.sqrt(np.mean((out - base)**2)) < np.sqrt(np.mean((f0 - base)**2))

    rgb = np.full((16, 16, 3), 80, dtype=np.uint8)
    rgb[4, 4] = (80, 220, 80)
    defringed = suppress_green_fringing(rgb, strength=0.7)
    assert defringed[4, 4, 1] < rgb[4, 4, 1]

    f_ghost = f0.copy()
    f_ghost[10:22, 12:26] += 800
    hdr, gmask = merge_hdr_deghosted((f0, f_ghost), (1.0, 1.0), white=16383, noise_dn=6.0)
    assert gmask[14, 16] and hdr[14, 16] == f0[14, 16]

    clipped = np.full((24, 32), 2000, dtype=np.uint16)
    clipped[4, 4] = 16383  # isolated clipped red site
    rec = reconstruct_clipped_highlights(clipped, white=16383)
    assert rec[4, 4] < 16383

    damped = suppress_moire_cfa(f0, strength=0.3, white=16383)
    assert damped.shape == f0.shape

    import cv2
    tex = base.astype(np.float32).copy()
    for cy, cx, r, val in ((20, 20, 8, 3200), (40, 50, 10, 1200), (22, 60, 7, 3500), (46, 22, 6, 1100)):
        cv2.circle(tex, (cx, cy), r, float(val), -1)
    t0 = np.clip(tex + rng.normal(0, 6.0, tex.shape), 0, 16382).astype(np.uint16)
    t1 = np.clip(tex + rng.normal(0, 6.0, tex.shape), 0, 16382).astype(np.uint16)
    prov = run_mosaic_pipeline((t0, t1), tmp_path / "preset_out",
                               white=16383, noise_dn=6.0, preset="detail_preserve")
    assert prov["preset"] == "detail_preserve"
    assert prov["accepted_frame_count"] == 2
    assert prov["variance_tiff"] == "variance.tiff"
    assert (tmp_path / "preset_out" / "variance.tiff").exists()


def test_geometry_wave3_helpers():
    assert triangle_signed_area([(0, 0), (1, 0), (0, 1)]) > 0.0
    assert triangle_signed_area([(0, 0), (0, 1), (1, 0)]) < 0.0
    patch = np.zeros((32, 32), dtype=np.float32)
    patch[:, 16:] = 100.0  # vertical edge -> tangent ~ +/- 90 deg
    angle = estimate_edge_angle_deg(patch)
    assert abs(abs(angle) - 90.0) < 5.0
