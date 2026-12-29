import cv2
import numpy as np

from geometry_advanced import (
    dense_flow_fallback,
    find_seamline_mask,
    fit_radial_distortion,
    mutual_information_score,
    piecewise_affine_mesh_warp,
    psf_width_ratio,
    refine_keypoints_subpixel,
)
from raw_advanced import (
    burst_superres_2x,
    merge_hdr_brackets,
    pixel_aperture_psf,
    quality_metrics_summary,
    reconstruct_irls,
    temporal_ghost_mask,
    tv_denoise_cfa,
)
from sensor import (
    apply_vignetting_correction,
    equalize_green_channels,
    noise_model_for_iso,
    suppress_banding,
)


def test_group_a_advanced_raw_and_sensor():
    rn, sg = noise_model_for_iso(1600)
    assert rn > 0 and sg > 0
    rn_mid, _ = noise_model_for_iso(1200)
    assert noise_model_for_iso(800)[0] < rn_mid < noise_model_for_iso(1600)[0]

    mosaic = np.full((32, 40), 2000, dtype=np.uint16)
    mosaic[0::2, 1::2] = 2040  # slight G1/G2 imbalance
    eq = equalize_green_channels(mosaic, white=16383)
    assert abs(float(eq[0::2, 1::2].mean()) - float(eq[1::2, 0::2].mean())) <= 2.0

    banded = mosaic.copy()
    banded[4, :] = 2080
    debanded = suppress_banding(banded, axis="rows", strength=1.0, white=16383)
    assert abs(float(debanded[4, :].mean()) - float(debanded[6, :].mean())) < abs(
        float(banded[4, :].mean()) - float(banded[6, :].mean())
    )

    flat = np.full((32, 40), 0.5, dtype=np.float32)
    flat[16, 20] = 1.0
    corr = apply_vignetting_correction(np.full((32, 40), 1000, dtype=np.uint16), flat, white=16383)
    assert corr[0, 0] > corr[16, 20]

    psf = pixel_aperture_psf(f_stop=5.6)
    assert psf.shape == (5, 5) and abs(psf.sum() - 1.0) < 1e-9

    rng = np.random.default_rng(13)
    clean = np.full((32, 40), 2000.0)
    f0 = np.clip(clean + rng.normal(0, 6, clean.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(clean + rng.normal(0, 6, clean.shape), 0, 16382).astype(np.uint16)
    irls = reconstruct_irls((f0, f1), ((0, 0), (0, 0)), white=16383, noise_dn=6.0)
    assert np.sqrt(np.mean((irls - clean)**2)) < np.sqrt(np.mean((f0 - clean)**2))

    tv = tv_denoise_cfa(f0, weight=2.0, iterations=8, white=16383)
    assert np.sqrt(np.mean((tv - clean)**2)) < np.sqrt(np.mean((f0 - clean)**2))

    moved = f0.copy()
    moved[10:20, 12:24] += 500
    gmask = temporal_ghost_mask(f0, moved, noise_dn=6.0)
    assert gmask[12, 14] and not gmask[0, 0]

    sr, weights = burst_superres_2x((f0, f1), ((0, 0), (0.5, 0.5)), white=16383)
    assert sr.shape == (64, 80) and weights.sum() > 0

    hdr = merge_hdr_brackets(
        (np.full((16, 16), 1000, np.uint16), np.full((16, 16), 4000, np.uint16)),
        (1.0, 4.0), white=16383,
    )
    assert abs(float(hdr.mean()) - 1000.0) < 2.0

    metrics = quality_metrics_summary(irls, clean, white=16383)
    assert metrics["psnr_db"] > 60.0 and metrics["ssim_global"] > 0.99


def test_group_b_geometry_and_flow():
    rng = np.random.default_rng(29)
    base = np.full((120, 160), 40, dtype=np.uint8)
    for x, y, r, v in rng.integers([12, 12, 3, 120], [148, 108, 10, 240], (70, 4)):
        cv2.circle(base, (int(x), int(y)), int(r), int(v), -1)
    src = cv2.warpAffine(base, np.float32([[1, 0, 2], [0, 1, 1]]), (160, 120))
    warped, flow, valid = dense_flow_fallback(base, src)
    assert warped.shape == base.shape and flow.shape == (120, 160, 2) and valid.mean() > 0.8

    pts = np.float32([[10, 10], [150, 10], [150, 110], [10, 110], [80, 60]])
    mesh_out, mesh_mask = piecewise_affine_mesh_warp(base, pts, pts, base.shape)
    assert mesh_out.shape == base.shape and mesh_mask.mean() > 0.5

    k1 = fit_radial_distortion(pts, pts, base.shape)
    assert abs(k1) < 1e-6

    blurred = cv2.GaussianBlur(base, (0, 0), 2.0)
    assert psf_width_ratio(base, blurred) > 1.15
    assert mutual_information_score(base, base) > mutual_information_score(base, np.flipud(base))

    refined = refine_keypoints_subpixel(base, [[80.0, 60.0]])
    assert refined.shape == (1, 2)

    overlap = np.ones((40, 60), dtype=bool)
    seam = find_seamline_mask(np.zeros((40, 60), np.uint8), np.zeros((40, 60), np.uint8), overlap)
    assert seam.shape == (40, 60) and seam[:, 0].all()
