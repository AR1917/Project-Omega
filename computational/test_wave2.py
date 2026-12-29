import cv2
import numpy as np

from compare_reports import compare_json_dicts
from omega_pano import homography_condition_ok, stitch_pair
from raw_wave2 import (
    detect_hot_pixels,
    estimate_in_frame_noise,
    estimate_posterior_variance,
    suppress_ca_fringing,
    winsorized_mean_stack,
)


def test_raw_wave2_helpers():
    rng = np.random.default_rng(19)
    clean = np.full((64, 80), 2000.0)
    f0 = np.clip(clean + rng.normal(0, 8.0, clean.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(clean + rng.normal(0, 8.0, clean.shape), 0, 16382).astype(np.uint16)
    f2 = np.clip(clean + rng.normal(0, 8.0, clean.shape), 0, 16382).astype(np.uint16)
    f_bad = f2.copy()
    f_bad[10, 12] = 9000  # transient outlier

    sigma = estimate_in_frame_noise(f0, white=16383)
    assert 4.0 < sigma < 14.0

    dark0 = np.clip(512 + rng.normal(0, 2.0, (32, 32)), 0, 16382).astype(np.uint16)
    dark1 = np.clip(512 + rng.normal(0, 2.0, (32, 32)), 0, 16382).astype(np.uint16)
    dark0[8, 10] = 900
    dark1[8, 10] = 910
    hot = detect_hot_pixels((dark0, dark1), sigma_thresh=6.0)
    assert hot[8, 10] and not hot[0, 0]

    stacked = winsorized_mean_stack((f0, f1, f_bad), trim_ratio=0.34, white=16383)
    assert stacked[10, 12] < 3000  # transient outlier suppressed

    var_map = estimate_posterior_variance((f0, f1, f2), white=16383)
    assert var_map.shape == f0.shape and float(np.median(var_map)) > 0.0

    rgb = np.full((16, 16, 3), 100, dtype=np.uint8)
    rgb[8, 8] = (220, 100, 220)  # bright purple fringe
    defringed = suppress_ca_fringing(rgb, strength=0.8)
    assert defringed[8, 8, 0] < rgb[8, 8, 0] and defringed[8, 8, 2] < rgb[8, 8, 2]


def test_omega_pano_and_compare_reports():
    assert homography_condition_ok(np.eye(3))
    assert not homography_condition_ok(np.zeros((3, 3)))

    rng = np.random.default_rng(103)
    ref = np.zeros((220, 300, 3), np.uint8)
    for x, y, r, g in rng.integers([15, 15, 3, 90], [285, 205, 11, 255], (140, 4)):
        cv2.circle(ref, (int(x), int(y)), int(r), (int(g), int(g), int(g)), -1)
    m = cv2.getRotationMatrix2D((150, 110), 3.0, 0.96)
    m[:, 2] += (18.0, -4.0)
    src = cv2.warpAffine(ref, m, (300, 220))
    stitched, overlap, rep = stitch_pair(ref, src, feather_px=7)
    assert stitched.shape == ref.shape and overlap.mean() > 0.6 and rep["condition_ok"]

    deltas = compare_json_dicts({"rms_dn": 6.0, "mtf50": 0.18}, {"rms_dn": 4.5, "mtf50": 0.19})
    assert deltas["rms_dn"]["delta"] == -1.5
