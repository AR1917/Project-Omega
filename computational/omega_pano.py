"""Parallax-safe composite / panorama stitching pipeline (#23, #28).

Reuses compare_transforms and find_seamline_mask from the shared registration core.
"""
import cv2
import numpy as np

if __package__:
    from .geometry_advanced import find_seamline_mask
    from .handheld_overlay import compare_transforms
else:
    from geometry_advanced import find_seamline_mask
    from handheld_overlay import compare_transforms


def homography_condition_ok(matrix, *, max_cond=1e5):
    """Reject ill-conditioned or degenerate homographies (#28)."""
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape != (3, 3) or not np.isfinite(m).all():
        return False
    if abs(np.linalg.det(m)) < 1e-9:
        return False
    return float(np.linalg.cond(m)) <= max_cond


def stitch_pair(reference, source, *, feather_px=9):
    """Align and stitch two images along a minimum-error DP seamline (#23).

    Returns (stitched_image, overlap_mask, report_dict).
    """
    ref_g = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY) if reference.ndim == 3 else reference
    src_g = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY) if source.ndim == 3 else source
    comp = compare_transforms(ref_g, src_g, cross_check=True)
    best = comp["best_model"]
    if best is None:
        raise ValueError("Registration failed for panorama pair")
    matrix = np.asarray(comp["models"][best]["matrix"], dtype=np.float64)
    if matrix.shape == (3, 3) and not homography_condition_ok(matrix):
        raise ValueError("Ill-conditioned homography rejected")

    h, w = reference.shape[:2]
    ones = np.ones(source.shape[:2], dtype=np.uint8)
    if matrix.shape == (2, 3):
        aligned = cv2.warpAffine(source, matrix, (w, h))
        overlap = cv2.warpAffine(ones, matrix, (w, h), flags=cv2.INTER_NEAREST).astype(bool)
    else:
        aligned = cv2.warpPerspective(source, matrix, (w, h))
        overlap = cv2.warpPerspective(ones, matrix, (w, h), flags=cv2.INTER_NEAREST).astype(bool)

    seam_left = find_seamline_mask(reference, aligned, overlap)
    alpha = seam_left.astype(np.float32)
    if feather_px > 1:
        k = int(feather_px) | 1
        alpha = cv2.GaussianBlur(alpha, (k, k), 0.0)
    # Keep non-overlap regions strictly equal to whichever image has valid pixels
    alpha = np.where(overlap, alpha, 1.0)
    if reference.ndim == 3:
        alpha_b = alpha[..., None]
    else:
        alpha_b = alpha
    stitched = np.rint(
        alpha_b * reference.astype(np.float32) + (1.0 - alpha_b) * aligned.astype(np.float32)
    ).astype(reference.dtype)
    return stitched, overlap, {
        "selected_model": best,
        "overlap_fraction": float(overlap.mean()),
        "condition_ok": True,
    }


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--feather-px", type=int, default=9)
    args = parser.parse_args()
    ref = cv2.imread(str(args.reference))
    src = cv2.imread(str(args.source))
    if ref is None or src is None:
        raise ValueError("Could not decode both input images")
    stitched, _, rep = stitch_pair(ref, src, feather_px=args.feather_px)
    cv2.imwrite(str(args.output), stitched)
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
