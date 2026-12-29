"""Parallax-safe composite / panorama stitching pipeline (#23, #28).

Reuses compare_transforms and find_seamline_mask from the shared registration core.
"""
import cv2
import numpy as np
import tifffile

if __package__:
    from .geometry_advanced import find_seamline_mask, multiband_blend
    from .handheld_overlay import compare_transforms
else:
    from geometry_advanced import find_seamline_mask, multiband_blend
    from handheld_overlay import compare_transforms


def homography_condition_ok(matrix, *, max_cond=1e5):
    """Reject ill-conditioned or degenerate homographies (#28)."""
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape != (3, 3) or not np.isfinite(m).all():
        return False
    if abs(np.linalg.det(m)) < 1e-9:
        return False
    return float(np.linalg.cond(m)) <= max_cond


def _project(image, projection, focal_px):
    h, w = image.shape[:2]
    if projection == "planar":
        return image, np.ones((h,w), bool)
    if (projection not in ("cylindrical", "spherical") or focal_px is None
            or not np.isfinite(focal_px) or focal_px <= max(h,w)/np.pi):
        raise ValueError("Projected panoramas require valid measured focal length in pixels")
    y, x = np.indices((h,w), dtype=np.float32)
    cx, cy = (w-1)/2, (h-1)/2
    theta, vertical = (x-cx)/focal_px, (y-cy)/focal_px
    map_x = cx+focal_px*np.tan(theta)
    map_y = cy+focal_px*(np.tan(vertical) if projection=="spherical" else vertical)/np.cos(theta)
    valid = (map_x>=0)&(map_x<=w-1)&(map_y>=0)&(map_y<=h-1)
    return cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR), valid


def _feature_image(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    if gray.dtype == np.uint8:
        return gray
    lo, hi = np.percentile(gray, [1, 99])
    return np.clip((gray-lo)*255/max(hi-lo, 1e-10), 0, 255).astype(np.uint8)


def stitch_pair(reference, source, *, feather_px=9, min_overlap=.05,
                projection="planar", focal_px=None, blend_levels=0):
    """Align and stitch two images along a minimum-error DP seamline (#23).

    Returns (stitched_image, overlap_mask, report_dict).
    """
    if (not isinstance(feather_px, int) or not 0 <= feather_px <= 4095
            or not isinstance(blend_levels, int) or not 0 <= blend_levels <= 8
            or not np.isfinite(min_overlap) or not 0 <= min_overlap <= 1
            or reference.dtype != source.dtype or reference.dtype not in (np.uint8, np.uint16, np.float32)
            or any(im.ndim not in (2,3) or (im.ndim == 3 and im.shape[2] != 3)
                   or min(im.shape[:2]) < 8 or not np.isfinite(im).all() for im in (reference, source))
            or reference.ndim != source.ndim):
        raise ValueError("Invalid image, overlap or feather parameters")
    reference, ref_valid = _project(reference, projection, focal_px)
    source, src_valid = _project(source, projection, focal_px)
    ref_g, src_g = map(_feature_image, (reference, source))
    comp = compare_transforms(ref_g, src_g, cross_check=True)
    best = comp["best_model"]
    if best is None:
        raise ValueError("Registration failed for panorama pair")
    matrix = np.asarray(comp["models"][best]["matrix"], dtype=np.float64)
    if matrix.shape == (3, 3) and not homography_condition_ok(matrix):
        raise ValueError("Ill-conditioned homography rejected")

    h, w = reference.shape[:2]
    ones = src_valid.astype(np.float32)
    if matrix.shape == (2, 3):
        aligned = cv2.warpAffine(source, matrix, (w, h))
        overlap = cv2.warpAffine(ones, matrix, (w, h), flags=cv2.INTER_LINEAR) >= 1
    else:
        aligned = cv2.warpPerspective(source, matrix, (w, h))
        overlap = cv2.warpPerspective(ones, matrix, (w, h), flags=cv2.INTER_LINEAR) >= 1

    source_support = overlap
    overlap = ref_valid & source_support
    if not overlap.any() or overlap.mean() < min_overlap:
        raise ValueError("Panorama overlap below threshold")
    seam_left = find_seamline_mask(reference, aligned, overlap)
    alpha = seam_left.astype(np.float32)
    if feather_px > 1:
        k = int(feather_px) | 1
        alpha = cv2.GaussianBlur(alpha, (k, k), 0.0)
    # Keep non-overlap regions strictly equal to whichever image has valid pixels
    alpha = np.where(overlap, alpha, np.where(source_support, 0., 1.)).astype(np.float32)
    if reference.ndim == 3:
        alpha_b = alpha[..., None]
    else:
        alpha_b = alpha
    if blend_levels:
        first = np.where(alpha_b == 0, aligned, reference)
        second = np.where(alpha_b == 1, reference, aligned)
        mixed = multiband_blend(first, second, alpha, blend_levels)
        mixed = np.where(alpha_b == 0, aligned, np.where(alpha_b == 1, reference, mixed))
    else:
        mixed = alpha_b * reference + (1.0-alpha_b) * aligned
    if not np.isfinite(mixed).all():
        raise ValueError("Nonfinite panorama")
    if reference.dtype == np.float32:
        stitched = mixed
    else:
        stitched = np.rint(np.clip(mixed, 0, np.iinfo(reference.dtype).max)).astype(reference.dtype)
    return stitched, overlap, {
        "selected_model": best,
        "overlap_fraction": float(overlap.mean()),
        "condition_ok": True,
        "projection": projection,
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
    parser.add_argument("--min-overlap", type=float, default=.05)
    parser.add_argument("--projection", choices=("planar", "cylindrical", "spherical"), default="planar")
    parser.add_argument("--focal-px", type=float)
    parser.add_argument("--blend-levels", type=int, default=0)
    args = parser.parse_args()

    def read(path):
        if path.suffix.lower() in (".tif", ".tiff"):
            data = tifffile.imread(path)
            return data[..., ::-1] if data.ndim == 3 else data
        return cv2.imread(str(path), cv2.IMREAD_UNCHANGED)

    ref, src = read(args.reference), read(args.source)
    if ref is None or src is None:
        parser.error("Could not decode both input images")
    stitched, _, rep = stitch_pair(ref, src, feather_px=args.feather_px, min_overlap=args.min_overlap,
                                  projection=args.projection, focal_px=args.focal_px,
                                  blend_levels=args.blend_levels)
    suffix = args.output.suffix.lower()
    if suffix in (".tif", ".tiff"):
        with args.output.open("xb") as stream:
            tifffile.imwrite(stream, stitched[..., ::-1] if stitched.ndim == 3 else stitched)
    else:
        if stitched.dtype != np.uint8:
            parser.error("Use a TIFF destination to preserve sample precision")
        ok, encoded = cv2.imencode(suffix, stitched)
        if not ok:
            parser.error("Could not encode the output")
        with args.output.open("xb") as stream:
            stream.write(encoded.tobytes())
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
