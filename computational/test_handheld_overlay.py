import cv2
import numpy as np

from handheld_overlay import estimate_similarity, overlay


def test_rotation_scale_and_overlap():
    rng = np.random.default_rng(107)
    ref = np.zeros((320, 420, 3), np.uint8)
    for x, y, radius, gray in rng.integers([15, 15, 2, 70], [405, 305, 10, 255], (180, 4)):
        cv2.circle(ref, (int(x), int(y)), int(radius), (int(gray),)*3, -1)
    matrix = cv2.getRotationMatrix2D((210, 160), 12, .87)
    matrix[:, 2] += (20, -12)
    source = cv2.warpAffine(ref, matrix, (420, 320))
    estimated = estimate_similarity(ref, source)
    assert np.max(np.abs(estimated @ np.array([210, 160, 1]) -
                         cv2.invertAffineTransform(matrix) @ np.array([210, 160, 1]))) < .5
    image, overlap = overlay(ref, source, estimated, mode="difference")
    assert .7 < overlap.mean() < 1
    np.testing.assert_array_equal(image[~overlap], ref[~overlap])
