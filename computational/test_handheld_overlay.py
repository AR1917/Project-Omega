import cv2
import numpy as np

from handheld_overlay import compare_transforms, estimate_similarity, overlay


def _synthetic_scene(seed=107, shape=(320, 420, 3)):
    rng = np.random.default_rng(seed)
    ref = np.zeros(shape, np.uint8)
    for x, y, radius, gray in rng.integers([15, 15, 2, 70], [shape[1] - 15, shape[0] - 15, 10, 255], (180, 4)):
        cv2.circle(ref, (int(x), int(y)), int(radius), (int(gray),)*3, -1)
    return ref


def test_rotation_scale_and_overlap():
    ref = _synthetic_scene()
    matrix = cv2.getRotationMatrix2D((210, 160), 12, .87)
    matrix[:, 2] += (20, -12)
    source = cv2.warpAffine(ref, matrix, (420, 320))
    estimated = estimate_similarity(ref, source)
    assert np.max(np.abs(estimated @ np.array([210, 160, 1]) -
                         cv2.invertAffineTransform(matrix) @ np.array([210, 160, 1]))) < .5
    image, overlap = overlay(ref, source, estimated, mode="difference")
    assert .7 < overlap.mean() < 1
    np.testing.assert_array_equal(image[~overlap], ref[~overlap])


def test_compare_transforms_similarity_vs_homography_holdouts():
    ref = _synthetic_scene(seed=211)
    sim_m = cv2.getRotationMatrix2D((210, 160), -8, 0.92)
    sim_m[:, 2] += (10, 8)
    sim_src = cv2.warpAffine(ref, sim_m, (420, 320))
    sim_report = compare_transforms(ref, sim_src)
    assert sim_report["best_model"] == "similarity"
    assert sim_report["models"]["similarity"]["holdout_folds"] >= 3
    assert sim_report["models"]["similarity"]["holdout_rmse_px"] < 1.0

    src_pts = np.float32([[20, 20], [400, 20], [400, 300], [20, 300]])
    dst_pts = np.float32([[35, 25], [390, 45], [375, 285], [15, 305]])
    persp = cv2.getPerspectiveTransform(src_pts, dst_pts)
    persp_src = cv2.warpPerspective(ref, persp, (420, 320))
    persp_report = compare_transforms(ref, persp_src)
    assert persp_report["best_model"] == "homography"
    hom_entry = persp_report["models"]["homography"]
    assert hom_entry["valid"] and hom_entry["holdout_rmse_px"] < 1.5
    comp, valid = overlay(ref, persp_src, hom_entry["matrix"], mode="blend")
    assert 0.7 < valid.mean() < 1.0
    assert comp.shape == ref.shape
