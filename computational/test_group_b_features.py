import cv2
import numpy as np

from cfa_registration import estimate_similarity_cfa, estimate_translation_pyramid
from handheld_overlay import compare_transforms
from real_pair_overlay import analyze_arrays, check_exposure_metadata, evaluate_mesh_warp


def test_cfa_pyramid_and_similarity():
    rng = np.random.default_rng(17)
    base = np.full((192, 224), 2000.0, dtype=np.float32)
    for y, x, r, val in rng.integers([20, 20, 4, 400], [172, 204, 14, 2400], (90, 4)):
        cv2.circle(base, (int(x), int(y)), int(r), float(val), -1)
    base = cv2.GaussianBlur(base, (0, 0), 1.5)
    ref = np.clip(base, 0, 16382).astype(np.uint16)

    # Shift by (10, -8) even sensor pixels
    m = np.float32([[1, 0, -8], [0, 1, 10]])
    src = np.clip(cv2.warpAffine(base, m, (224, 192)), 0, 16382).astype(np.uint16)
    est = estimate_translation_pyramid(ref, src, white=16383, max_shift=64)
    assert est is not None
    assert abs(est[0] - 10.0) < 1.5 and abs(est[1] - (-8.0)) < 1.5

    # CFA green-proxy similarity (rotation + scale)
    rm = cv2.getRotationMatrix2D((112, 96), 5.0, 0.94)
    src_rot = np.clip(cv2.warpAffine(base, rm, (224, 192)), 0, 16382).astype(np.uint16)
    mat = estimate_similarity_cfa(ref, src_rot, white=16383)
    assert mat.shape == (2, 3)


def test_group_b_registration_and_pair_diagnostics():
    rng = np.random.default_rng(55)
    ref = np.full((260, 340, 3), 12000, dtype=np.uint16)
    for x, y, r, val in rng.integers([18, 18, 3, 22000], [322, 242, 11, 52000], (160, 4)):
        cv2.circle(ref, (int(x), int(y)), int(r), (int(val), int(val * 0.95), int(val * 0.9)), -1)
    ref = cv2.GaussianBlur(ref, (0, 0), 0.9)
    m = cv2.getRotationMatrix2D((170, 130), 4.0, 0.96)
    m[:, 2] += (6.0, -4.0)
    src = cv2.warpAffine(ref, m, (340, 260))

    comp = compare_transforms(
        (cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY) / 256).astype(np.uint8),
        (cv2.cvtColor(src, cv2.COLOR_RGB2GRAY) / 256).astype(np.uint8),
        grid=(4, 4, 50), cross_check=True, robust_method="magsac",
    )
    assert comp["best_model"] in ("similarity", "affine", "homography")

    report = analyze_arrays(
        ref, src,
        ref_meta={"aperture": 4.0, "shutter_s": 0.01, "iso": 100},
        src_meta={"aperture": 5.6, "shutter_s": 0.01, "iso": 100},
    )
    assert report["tile_residuals"]["grid"] == [6, 8]
    assert report["tile_residuals"]["valid_tiles"] > 0
    assert report["exposure_check"]["classification"] == "alignment_only_not_for_fusion"
    assert "aperture" in report["exposure_check"]["mismatches"]
    assert evaluate_mesh_warp({"p95_residual_px": 2.5})["recommended"] is True
    assert evaluate_mesh_warp({"p95_residual_px": 0.3})["recommended"] is False
    assert check_exposure_metadata(
        {"aperture": 4.0, "shutter_s": 0.01, "iso": 100},
        {"aperture": 4.0, "shutter_s": 0.01, "iso": 100},
    )["matched"] is True
