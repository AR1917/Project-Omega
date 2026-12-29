import json

import cv2
import numpy as np

from real_pair_overlay import analyze_arrays, compute_pair_confidence


def _textured_rgb16(shape=(280, 360, 3), seed=313):
    rng = np.random.default_rng(seed)
    canvas = np.full(shape, 12000, dtype=np.uint16)
    for x, y, r, val in rng.integers([20, 20, 3, 22000], [shape[1] - 20, shape[0] - 20, 12, 52000], (160, 4)):
        cv2.circle(canvas, (int(x), int(y)), int(r), (int(val), int(val * 0.9), int(val * 0.8)), -1)
    return cv2.GaussianBlur(canvas, (0, 0), 0.9)


def test_compute_pair_confidence_rejects_exposure_and_defocus():
    ref = _textured_rgb16()
    overlap = np.ones(ref.shape[:2], dtype=bool)

    conf_match, mask_match, summary_match = compute_pair_confidence(ref, ref.copy(), overlap)
    assert summary_match["reliable_fraction_of_overlap"] > 0.99
    assert conf_match.min() > 0.95
    assert mask_match.all()

    brighter = np.clip(ref.astype(np.float32) * 1.45, 0, 65535).astype(np.uint16)
    _, mask_rad, summary_rad = compute_pair_confidence(ref, brighter, overlap)
    assert summary_rad["reliable_fraction_of_overlap"] < 0.05
    assert not mask_rad.all()

    half_blurred = ref.copy()
    half_blurred[:, 180:] = cv2.GaussianBlur(ref[:, 180:], (0, 0), 3.0)
    _, mask_blur, summary_blur = compute_pair_confidence(ref, half_blurred, overlap)
    assert mask_blur[:, :140].mean() > 0.95
    assert mask_blur[:, 220:].mean() < 0.25
    assert 0.35 < summary_blur["reliable_fraction_of_overlap"] < 0.75


def test_analyze_arrays_exports_confidence_and_model_comparison(tmp_path):
    ref = _textured_rgb16(shape=(300, 400, 3), seed=401)
    m = cv2.getRotationMatrix2D((200, 150), 6.0, 0.94)
    m[:, 2] += (12.0, -8.0)
    src = cv2.warpAffine(ref, m, (400, 300))

    out_dir = tmp_path / "pair_diag"
    report = analyze_arrays(ref, src, out_dir)
    assert report["selected_model"] in ("similarity", "affine", "homography")
    assert report["confidence_summary"]["reliable_fraction_of_overlap"] > 0.85
    assert report["transform_comparison"]["models"]["similarity"]["holdout_folds"] >= 3
    assert (out_dir / "confidence.tiff").exists()
    assert (out_dir / "reliable_mask.tiff").exists()
    saved = json.loads((out_dir / "report.json").read_text())
    assert saved["selected_model"] == report["selected_model"]
