"""Desktop overlay for planar or distant scenes with modest perspective change."""
import argparse
from pathlib import Path

import cv2
import numpy as np


def _match_features(reference, source, *, nfeatures=4000, ratio=0.75, min_matches=12,
                    grid=None, cross_check=False):
    """Detect SIFT keypoints and return matched (src_pts, ref_pts) float32 arrays."""
    detector = cv2.SIFT_create(nfeatures=nfeatures)
    ref_points, ref_desc = detector.detectAndCompute(reference, None)
    src_points, src_desc = detector.detectAndCompute(source, None)
    if ref_desc is None or src_desc is None or len(ref_desc) < 2 or len(src_desc) < 2:
        raise ValueError("Insufficient image features")
    matcher = cv2.BFMatcher()
    pairs = matcher.knnMatch(src_desc, ref_desc, k=2)
    matches = [pair[0] for pair in pairs
               if len(pair) == 2 and pair[0].distance < ratio * pair[1].distance]
    if cross_check:
        rev_pairs = matcher.knnMatch(ref_desc, src_desc, k=2)
        rev_best = {p[0].queryIdx: p[0].trainIdx for p in rev_pairs
                    if len(p) == 2 and p[0].distance < ratio * p[1].distance}
        matches = [m for m in matches if rev_best.get(m.trainIdx) == m.queryIdx]
    if grid is not None:
        rows, cols, per_cell = grid
        h, w = reference.shape[:2]
        buckets = {}
        for m in sorted(matches, key=lambda item: item.distance):
            rx, ry = ref_points[m.trainIdx].pt
            cell = (min(rows - 1, int(ry * rows / max(h, 1))),
                    min(cols - 1, int(rx * cols / max(w, 1))))
            bucket = buckets.setdefault(cell, [])
            if len(bucket) < per_cell:
                bucket.append(m)
        matches = [m for bucket in buckets.values() for m in bucket]
    if len(matches) < min_matches:
        raise ValueError("Insufficient matching features")
    src = np.float32([src_points[m.queryIdx].pt for m in matches])
    ref = np.float32([ref_points[m.trainIdx].pt for m in matches])
    return src, ref


def _reprojection_errors(matrix, src, ref):
    """Compute Euclidean reprojection error in pixels for 2x3 affine or 3x3 homography."""
    matrix = np.asarray(matrix, dtype=np.float64)
    ones = np.ones((len(src), 1), dtype=np.float64)
    hom = np.hstack([src.astype(np.float64), ones])
    if matrix.shape == (2, 3):
        projected = hom @ matrix.T
    elif matrix.shape == (3, 3):
        warped = hom @ matrix.T
        denom = np.where(np.abs(warped[:, 2:3]) > 1e-12, warped[:, 2:3], 1e-12)
        projected = warped[:, :2] / denom
    else:
        raise ValueError(f"Unsupported transform shape: {matrix.shape}")
    return np.linalg.norm(projected - ref.astype(np.float64), axis=1)


def _fit_model(model_name, src, ref, *, ransac=True, reproj_threshold=2.0, robust_method="ransac"):
    """Fit similarity, affine, or homography transform and return (matrix, inlier_mask)."""
    magsac = getattr(cv2, "USAC_MAGSAC", cv2.RANSAC)
    if model_name == "similarity":
        if ransac:
            return cv2.estimateAffinePartial2D(src, ref, method=cv2.RANSAC, ransacReprojThreshold=reproj_threshold)
        matrix, mask = cv2.estimateAffinePartial2D(src, ref, method=cv2.LMEDS)
        return matrix, mask
    if model_name == "affine":
        if ransac:
            return cv2.estimateAffine2D(src, ref, method=cv2.RANSAC, ransacReprojThreshold=reproj_threshold)
        matrix, mask = cv2.estimateAffine2D(src, ref, method=cv2.LMEDS)
        return matrix, mask
    if model_name == "homography":
        ransac_flag = magsac if robust_method == "magsac" else cv2.RANSAC
        method = ransac_flag if ransac else 0
        return cv2.findHomography(src, ref, method=method, ransacReprojThreshold=reproj_threshold)
    raise ValueError(f"Unsupported transform model: {model_name}")


def _coverage_fraction(points, image_shape):
    if len(points) < 3:
        return 0.0
    return float(cv2.contourArea(cv2.convexHull(points.astype(np.float32))) / np.prod(image_shape[:2]))


def _spatial_holdout_errors(model_name, src_inliers, ref_inliers, *, reproj_threshold=2.0):
    """Evaluate 4-quadrant spatial holdout reprojection errors on inlier correspondences."""
    if len(ref_inliers) < 12:
        return [], 0
    mid_x = float(np.median(ref_inliers[:, 0]))
    mid_y = float(np.median(ref_inliers[:, 1]))
    quadrants = (
        (ref_inliers[:, 0] <= mid_x) & (ref_inliers[:, 1] <= mid_y),
        (ref_inliers[:, 0] > mid_x) & (ref_inliers[:, 1] <= mid_y),
        (ref_inliers[:, 0] <= mid_x) & (ref_inliers[:, 1] > mid_y),
        (ref_inliers[:, 0] > mid_x) & (ref_inliers[:, 1] > mid_y),
    )
    min_train = 4 if model_name == "homography" else 3
    holdout_errors = []
    folds = 0
    for hold_mask in quadrants:
        train_mask = ~hold_mask
        if hold_mask.sum() < 2 or train_mask.sum() < min_train:
            continue
        matrix, _ = _fit_model(
            model_name, src_inliers[train_mask], ref_inliers[train_mask],
            ransac=False, reproj_threshold=reproj_threshold)
        if matrix is None or not np.isfinite(matrix).all():
            continue
        errs = _reprojection_errors(matrix, src_inliers[hold_mask], ref_inliers[hold_mask])
        if np.isfinite(errs).all():
            holdout_errors.extend(errs.tolist())
            folds += 1
    return holdout_errors, folds


def compare_transforms(reference, source, *, reproj_threshold=2.0, min_inliers=12, min_coverage=0.015,
                       grid=None, cross_check=False, robust_method="ransac",
                       min_overlap=0.0, max_holdout_rms_px=None, max_parallax_px=None):
    """Compare similarity, affine, and homography registration with spatial holdouts."""
    if (not 0 <= min_overlap <= 1 or any(limit is not None and
            (not np.isfinite(limit) or limit <= 0) for limit in (max_holdout_rms_px, max_parallax_px))):
        raise ValueError("Invalid registration quality limits")
    src, ref = _match_features(reference, source, min_matches=min_inliers,
                               grid=grid, cross_check=cross_check)
    size = (reference.shape[1], reference.shape[0])
    ones = np.ones(source.shape[:2], np.uint8)
    models = {}
    for name in ("similarity", "affine", "homography"):
        matrix, mask = _fit_model(name, src, ref, ransac=True, reproj_threshold=reproj_threshold,
                                  robust_method=robust_method)
        if matrix is None or mask is None or not np.isfinite(matrix).all():
            models[name] = {"valid": False, "reason": "fit_failed"}
            continue
        keep = mask.ravel().astype(bool)
        inlier_count = int(keep.sum())
        inlier_fraction = float(keep.mean())
        src_cov = _coverage_fraction(src[keep], source.shape)
        ref_cov = _coverage_fraction(ref[keep], reference.shape)
        if inlier_count < min_inliers or inlier_fraction < 0.35 or min(src_cov, ref_cov) < min_coverage:
            models[name] = {
                "valid": False,
                "reason": "insufficient_inliers_or_coverage",
                "inlier_count": inlier_count,
                "inlier_fraction": inlier_fraction,
                "source_coverage": src_cov,
                "reference_coverage": ref_cov,
            }
            continue
        errs = _reprojection_errors(matrix, src[keep], ref[keep])
        hold_errs, folds = _spatial_holdout_errors(
            name, src[keep], ref[keep], reproj_threshold=reproj_threshold)
        if matrix.shape == (2, 3):
            warped_mask = cv2.warpAffine(ones, matrix, size, flags=cv2.INTER_NEAREST)
        else:
            warped_mask = cv2.warpPerspective(ones, matrix, size, flags=cv2.INTER_NEAREST)
        entry = {
            "valid": True,
            "matrix": matrix.tolist(),
            "inlier_count": inlier_count,
            "inlier_fraction": inlier_fraction,
            "source_coverage": src_cov,
            "reference_coverage": ref_cov,
            "overlap_fraction": float(warped_mask.astype(bool).mean()),
            "inlier_rmse_px": float(np.sqrt(np.mean(errs**2))),
            "inlier_median_px": float(np.median(errs)),
            "inlier_p95_px": float(np.percentile(errs, 95)),
            "inlier_max_px": float(np.max(errs)),
            "holdout_folds": folds,
        }
        if hold_errs:
            he = np.asarray(hold_errs, dtype=np.float64)
            entry.update({
                "holdout_rmse_px": float(np.sqrt(np.mean(he**2))),
                "holdout_median_px": float(np.median(he)),
                "holdout_p95_px": float(np.percentile(he, 95)),
            })
        # A large held-out tail is a parallax warning, including possible
        # mismatch or distortion. It does not identify a physical depth model.
        if entry["overlap_fraction"] < min_overlap:
            entry.update(valid=False, reason="insufficient_overlap")
        elif max_holdout_rms_px is not None and entry.get("holdout_rmse_px", np.inf) > max_holdout_rms_px:
            entry.update(valid=False, reason="holdout_rms_limit")
        elif max_parallax_px is not None and entry.get("holdout_p95_px", np.inf) > max_parallax_px:
            entry.update(valid=False, reason="holdout_tail_limit")
        models[name] = entry

    best_model = None
    best_score = float("inf")
    for name in ("similarity", "affine", "homography"):
        entry = models[name]
        if not entry.get("valid"):
            continue
        score = entry.get("holdout_rmse_px", entry["inlier_rmse_px"])
        if best_model is None or (score < best_score * 0.90 and (best_score - score) > 0.15):
            best_model = name
            best_score = score

    return {
        "matched_feature_count": int(len(src)),
        "best_model": best_model,
        "models": models,
    }


def estimate_similarity(reference, source):
    """Estimate a source-to-reference similarity matrix from BGR images."""
    src, ref = _match_features(reference, source, min_matches=12)
    matrix, mask = cv2.estimateAffinePartial2D(src, ref, ransacReprojThreshold=2)
    if matrix is None or mask.sum() < 12 or mask.mean() < .5:
        raise ValueError("Matching features do not support a global similarity")
    keep = mask.ravel().astype(bool)
    if any(_coverage_fraction(points[keep], image.shape) < .015
           for points, image in ((src, source), (ref, reference))):
        raise ValueError("Matching features cover too little of the image")
    return matrix


def overlay(reference, source, matrix, *, opacity=.5, mode="blend"):
    """Return comparison and valid overlap on the reference canvas."""
    if not 0 <= opacity <= 1 or mode not in ("blend", "difference", "checker"):
        raise ValueError("Invalid overlay settings")
    matrix = np.asarray(matrix, dtype=np.float64)
    size = reference.shape[1], reference.shape[0]
    if matrix.shape == (2, 3):
        aligned = cv2.warpAffine(source, matrix, size)
        valid = cv2.warpAffine(np.ones(source.shape[:2], np.float32), matrix, size) >= 1
    elif matrix.shape == (3, 3):
        aligned = cv2.warpPerspective(source, matrix, size)
        valid = cv2.warpPerspective(np.ones(source.shape[:2], np.float32), matrix, size) >= 1
    else:
        raise ValueError(f"Unsupported transform matrix shape: {matrix.shape}")
    if mode == "difference":
        comparison = cv2.absdiff(reference, aligned)
    elif mode == "checker":
        y, x = np.ogrid[:size[1], :size[0]]
        comparison = np.where(((x//64+y//64) % 2)[..., None], aligned, reference)
    else:
        comparison = cv2.addWeighted(reference, 1-opacity, aligned, opacity, 0)
    return np.where(valid[..., None], comparison, reference), valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("blend", "difference", "checker"), default="blend")
    parser.add_argument("--opacity", type=float, default=.5)
    parser.add_argument("--overlap", type=Path)
    parser.add_argument("--compare-models", action="store_true",
                        help="Compare similarity, affine, and homography with spatial holdouts")
    parser.add_argument("--robust", choices=("ransac", "magsac"), default="ransac")
    parser.add_argument("--manual", type=float, nargs=4, metavar=("DX", "DY", "DEGREES", "SCALE"),
                        help="Map source to reference by rotating/scaling around the source center, then translating")
    args = parser.parse_args()
    try:
        reference, source = (cv2.imread(str(path)) for path in (args.reference, args.source))
        if reference is None or source is None:
            raise ValueError("Could not decode both input images")
        if args.manual:
            dx, dy, angle, scale = args.manual
            if not np.isfinite(args.manual).all() or scale <= 0:
                raise ValueError("Invalid manual transform")
            matrix = cv2.getRotationMatrix2D((source.shape[1]/2, source.shape[0]/2), angle, scale)
            matrix[:, 2] += (dx, dy)
        elif args.compare_models:
            report = compare_transforms(reference, source, robust_method=args.robust)
            if report["best_model"] is None:
                raise ValueError("No transform model passed validation")
            matrix = np.asarray(report["models"][report["best_model"]]["matrix"], dtype=np.float64)
        else:
            matrix = estimate_similarity(reference, source)
        result, valid = overlay(reference, source, matrix,
                                opacity=args.opacity, mode=args.mode)
        outputs = [(args.output, result)]
        if args.overlap:
            outputs.append((args.overlap, valid.astype(np.uint8)*255))
        if len({path.resolve() for path, _ in outputs}) != len(outputs):
            raise ValueError("Output paths must be distinct")
        encoded = []
        for path, image in outputs:
            ok, data = cv2.imencode(path.suffix, image)
            if not ok:
                raise ValueError(f"Could not encode {path}")
            encoded.append((path, data))
        for path, data in encoded:
            with path.open("xb") as stream:
                stream.write(data.tobytes())
    except (ValueError, OSError, cv2.error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
