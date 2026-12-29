"""Export lossless full-resolution diagnostics for two user-provided ARWs."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import rawpy
import tifffile

if __package__:
    from .handheld_overlay import compare_transforms
else:
    from handheld_overlay import compare_transforms


def decode(path):
    with rawpy.imread(str(path)) as raw:
        image = raw.postprocess(output_bps=16, no_auto_bright=True,
                                use_camera_wb=True, gamma=(1, 1), user_flip=0)
        orientation = raw.sizes.flip
    if orientation == 5:
        return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if orientation == 6:
        return cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    if orientation == 3:
        return cv2.rotate(image, cv2.ROTATE_180)
    if orientation != 0:
        raise ValueError(f"Unsupported orientation {orientation}")
    return image


def _scale_matrix_to_full(matrix, scale):
    """Rescale a downsampled source->reference matrix back to full-resolution coordinates."""
    m = np.asarray(matrix, dtype=np.float64).copy()
    if m.shape == (2, 3):
        m[:, 2] /= scale
        return m
    if m.shape == (3, 3):
        s_full = np.diag([scale, scale, 1.0])
        s_inv = np.diag([1.0 / scale, 1.0 / scale, 1.0])
        m = s_inv @ m @ s_full
        if abs(m[2, 2]) > 1e-12:
            m /= m[2, 2]
        return m
    raise ValueError(f"Unsupported transform shape: {m.shape}")


def fit_radiometry(reference, aligned, overlap):
    """Fit reference = gain * source + offset on unsaturated overlap samples."""
    ref = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY)[::4, ::4].astype(float)
    src = cv2.cvtColor(aligned, cv2.COLOR_RGB2GRAY)[::4, ::4].astype(float)
    white = 65535. if reference.dtype == np.uint16 else 255.
    valid = overlap[::4, ::4] & (ref > .01*white) & (src > .01*white) & (ref < .95*white) & (src < .95*white)
    x, y = src[valid], ref[valid]
    if len(x) < 128 or np.ptp(x) < .03*white:
        return None
    for _ in range(3):
        slope, offset = np.linalg.lstsq(np.column_stack((x, np.ones(len(x)))), y, rcond=None)[0]
        residual = y-slope*x-offset
        scale = max(.002*white, 1.4826*np.median(abs(residual-np.median(residual))))
        keep = abs(residual-np.median(residual)) <= 2.5*scale
        if keep.sum() < 128 or np.ptp(x[keep]) < .03*white:
            return None
        x, y = x[keep], y[keep]
    if not .4 <= slope <= 2.5 or abs(offset) > .1*white:
        return None
    return dict(gain=float(slope), offset_dn=float(offset), fit_samples=int(len(x)))


def compute_pair_confidence(reference, aligned, overlap, *, sigma=16.0,
                            max_gain_deviation=0.25, min_sharpness_ratio=0.5,
                            max_normalized_residual=0.20, radiometry=None, return_sharpness=False):
    """Compute local radiometric and sharpness confidence on an aligned image pair.

    Returns (confidence_float32, reliable_mask_bool, summary_dict).
    """
    if reference.shape != aligned.shape or overlap.shape != reference.shape[:2]:
        raise ValueError("Reference, aligned, and overlap shapes must match")
    max_dn = 65535.0 if reference.dtype == np.uint16 else 255.0
    eps = 0.005 * max_dn
    ref_gray = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY).astype(np.float32)
    src_gray = cv2.cvtColor(aligned, cv2.COLOR_RGB2GRAY).astype(np.float32)

    if radiometry is not None:
        src_gray = src_gray * radiometry["gain"] + radiometry["offset_dn"]
    ref_mean = cv2.GaussianBlur(ref_gray, (0, 0), sigma)
    src_mean = cv2.GaussianBlur(src_gray, (0, 0), sigma)
    gain_ratio = (src_mean + eps) / (ref_mean + eps)
    rad_conf = np.clip(1.0 - np.abs(gain_ratio - 1.0) / max_gain_deviation, 0.0, 1.0)

    local_diff = cv2.GaussianBlur(np.abs(src_gray - ref_gray), (0, 0), sigma)
    norm_res = local_diff / np.maximum(ref_mean, eps)
    res_conf = np.clip(1.0 - norm_res / max_normalized_residual, 0.0, 1.0)

    ref_lap = np.abs(cv2.Laplacian(ref_gray, cv2.CV_32F))
    src_lap = np.abs(cv2.Laplacian(src_gray, cv2.CV_32F))
    ref_energy = cv2.GaussianBlur(ref_lap, (0, 0), sigma)
    src_energy = cv2.GaussianBlur(src_lap, (0, 0), sigma)
    texture_floor = 0.002 * max_dn
    sharpness_ratio = src_energy / np.maximum(ref_energy, 1e-6)
    sharp_conf = np.where(
        ref_energy <= texture_floor,
        1.0,
        np.clip((sharpness_ratio - min_sharpness_ratio) / max(1.0 - min_sharpness_ratio, 1e-6), 0.0, 1.0),
    )

    overlap_bool = overlap.astype(bool)
    confidence = (overlap_bool.astype(np.float32) * rad_conf * res_conf * sharp_conf).astype(np.float32)
    reliable_mask = overlap_bool & (confidence >= 0.5)

    if np.any(overlap_bool):
        textured = overlap_bool & (ref_energy > texture_floor)
        summary = {
            "overlap_fraction": float(overlap_bool.mean()),
            "reliable_fraction_of_canvas": float(reliable_mask.mean()),
            "reliable_fraction_of_overlap": float(reliable_mask[overlap_bool].mean()),
            "median_gain_ratio": float(np.median(gain_ratio[overlap_bool])),
            "median_sharpness_ratio": float(np.median(sharpness_ratio[textured])) if np.any(textured) else 1.0,
            "p95_normalized_residual": float(np.percentile(norm_res[overlap_bool], 95)),
        }
    else:
        summary = {
            "overlap_fraction": 0.0,
            "reliable_fraction_of_canvas": 0.0,
            "reliable_fraction_of_overlap": 0.0,
            "median_gain_ratio": 1.0,
            "median_sharpness_ratio": 1.0,
            "p95_normalized_residual": 0.0,
        }
    if return_sharpness:
        return confidence, reliable_mask, summary, np.where(overlap_bool, sharp_conf, 0)
    return confidence, reliable_mask, summary


def compute_tile_residuals(reference, aligned, overlap, *, rows=6, cols=8):
    """Measure per-tile local shift residuals (ECC/phaseCorrelate) and sharpness/gain grid (#18/#23)."""
    max_dn = 65535.0 if reference.dtype == np.uint16 else 255.0
    eps = 0.005 * max_dn
    ref_g = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY).astype(np.float32)
    src_g = cv2.cvtColor(aligned, cv2.COLOR_RGB2GRAY).astype(np.float32)
    h, w = ref_g.shape
    tiles = []
    for r in range(rows):
        y0, y1 = int(r * h / rows), int((r + 1) * h / rows)
        for c in range(cols):
            x0, x1 = int(c * w / cols), int((c + 1) * w / cols)
            ov = overlap[y0:y1, x0:x1].astype(bool)
            ov_frac = float(ov.mean()) if ov.size else 0.0
            if ov_frac < 0.8 or min(y1 - y0, x1 - x0) < 16:
                tiles.append({"row": r, "col": c, "valid": False, "overlap": ov_frac})
                continue
            rg = ref_g[y0:y1, x0:x1]
            sg = src_g[y0:y1, x0:x1]
            win = cv2.createHanningWindow((rg.shape[1], rg.shape[0]), cv2.CV_32F)
            (dx, dy), resp = cv2.phaseCorrelate(rg * win, sg * win)
            r_lap = float(np.mean(np.abs(cv2.Laplacian(rg, cv2.CV_32F))))
            s_lap = float(np.mean(np.abs(cv2.Laplacian(sg, cv2.CV_32F))))
            gain = float((sg.mean() + eps) / (rg.mean() + eps))
            tiles.append({
                "row": r, "col": c, "valid": True, "overlap": ov_frac,
                "dx_px": float(dx), "dy_px": float(dy),
                "residual_px": float(np.hypot(dx, dy)),
                "response": float(resp),
                "gain_ratio": gain,
                "sharpness_ratio": float(s_lap / max(r_lap, 1e-6)),
            })
    valid_res = [t["residual_px"] for t in tiles if t.get("valid")]
    return {
        "grid": [rows, cols],
        "valid_tiles": len(valid_res),
        "median_residual_px": float(np.median(valid_res)) if valid_res else None,
        "p95_residual_px": float(np.percentile(valid_res, 95)) if valid_res else None,
        "tiles": tiles,
    }


def evaluate_mesh_warp(tile_report, *, parallax_threshold_px=1.0):
    """Recommend whether piecewise-affine mesh warp fallback is warranted (#19)."""
    p95 = tile_report.get("p95_residual_px")
    needed = p95 is not None and p95 > parallax_threshold_px
    return {
        "recommended": bool(needed),
        "p95_residual_px": p95,
        "threshold_px": float(parallax_threshold_px),
        "mode": "piecewise_affine_mesh" if needed else "global_transform_sufficient",
    }


def check_exposure_metadata(ref_meta, src_meta):
    """Tag pairs with differing aperture/shutter/ISO as alignment-only (#24)."""
    if not ref_meta or not src_meta:
        return {"matched": False, "classification": "unknown_metadata", "mismatches": []}
    mismatches = []
    for key in ("aperture", "shutter_s", "iso"):
        rv, sv = ref_meta.get(key), src_meta.get(key)
        if rv is None or sv is None:
            continue
        if abs(float(rv) - float(sv)) > 1e-3 * max(1.0, abs(float(rv))):
            mismatches.append(key)
    matched = len(mismatches) == 0
    return {
        "matched": matched,
        "classification": "matched_burst_candidate" if matched else "alignment_only_not_for_fusion",
        "mismatches": mismatches,
    }


def analyze_arrays(reference, source, output_dir=None, *, max_dim=1200, refine_dim=0,
                   min_confidence=0.5, ref_meta=None, src_meta=None, robust_method="ransac", normalize=False):
    """Align two decoded RGB arrays, compare models with spatial holdouts, and score confidence."""
    scale = min(1.0, max_dim / max(*reference.shape[:2], *source.shape[:2]))
    if scale < 1.0:
        small = [cv2.resize(image, None, fx=scale, fy=scale,
                            interpolation=cv2.INTER_AREA) for image in (reference, source)]
    else:
        small = [reference, source]
    norm_scale = 256.0 if reference.dtype == np.uint16 else 1.0
    gray_small = [(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY) / norm_scale).astype(np.uint8)
                  for image in small]
    comparison = compare_transforms(gray_small[0], gray_small[1],
                                    grid=(4, 4, 80), cross_check=True,
                                    robust_method=robust_method)
    best_name = comparison["best_model"]
    if best_name is None:
        raise ValueError("No registration model passed geometric validation")

    for entry in comparison["models"].values():
        if entry.get("valid") and "matrix" in entry:
            entry["full_res_matrix"] = _scale_matrix_to_full(entry["matrix"], scale).tolist()
            for key in ("inlier_rmse_px", "inlier_median_px", "inlier_p95_px", "inlier_max_px",
                        "holdout_rmse_px", "holdout_median_px", "holdout_p95_px"):
                if key in entry:
                    entry[f"full_res_{key}"] = float(entry[key] / scale)

    matrix = np.asarray(comparison["models"][best_name]["full_res_matrix"], dtype=np.float64)
    size = (reference.shape[1], reference.shape[0])
    if matrix.shape == (2, 3):
        aligned = cv2.warpAffine(source, matrix, size)
        overlap = cv2.warpAffine(np.ones(source.shape[:2], np.uint8), matrix,
                                 size, flags=cv2.INTER_NEAREST).astype(bool)
    else:
        aligned = cv2.warpPerspective(source, matrix, size)
        overlap = cv2.warpPerspective(np.ones(source.shape[:2], np.uint8), matrix,
                                      size, flags=cv2.INTER_NEAREST).astype(bool)

    radiometry = fit_radiometry(reference, aligned, overlap) if normalize else None
    confidence, reliable_mask, conf_summary, sharpness_confidence = compute_pair_confidence(
        reference, aligned, overlap, radiometry=radiometry, return_sharpness=True)
    if min_confidence != 0.5:
        reliable_mask = overlap & (confidence >= float(min_confidence))
    tile_report = compute_tile_residuals(reference, aligned, overlap)
    mesh_eval = evaluate_mesh_warp(tile_report)
    exposure_check = check_exposure_metadata(ref_meta, src_meta)
    difference = cv2.absdiff(reference, aligned)
    report = {
        "selected_model": best_name,
        "source_to_reference_transform": matrix.tolist(),
        "source_to_reference_affine": matrix.tolist() if matrix.shape == (2, 3) else None,
        "overlap_fraction": float(overlap.mean()),
        "median_rgb_difference_dn": float(np.median(difference[overlap])) if np.any(overlap) else 0.0,
        "reference_shape": list(reference.shape),
        "source_shape": list(source.shape),
        "confidence_summary": conf_summary,
        "radiometry": radiometry,
        "tile_residuals": tile_report,
        "mesh_warp_evaluation": mesh_eval,
        "exposure_check": exposure_check,
        "transform_comparison": comparison,
    }

    if output_dir is not None:
        overlay_img = cv2.addWeighted(reference, .5, aligned, .5, 0)
        checker_y, checker_x = np.indices(reference.shape[:2])
        checker = np.where(((checker_x // 128 + checker_y // 128) % 2)[..., None], aligned, reference)
        ref_gray = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY)
        src_gray = cv2.cvtColor(aligned, cv2.COLOR_RGB2GRAY)
        u8_div = 256.0 if reference.dtype == np.uint16 else 1.0
        edges = np.stack((cv2.Canny((ref_gray / u8_div).astype(np.uint8), 40, 120),
                          cv2.Canny((src_gray / u8_div).astype(np.uint8), 40, 120),
                          np.zeros(reference.shape[:2], np.uint8)), axis=-1)
        sharpness = np.clip(32768 + np.abs(cv2.Laplacian(ref_gray.astype(np.float32), cv2.CV_32F))
                            - np.abs(cv2.Laplacian(src_gray.astype(np.float32), cv2.CV_32F)),
                            0, 65535).astype(np.uint16)
        products = dict(
            reference=reference,
            aligned=aligned,
            overlay=overlay_img,
            checker=checker,
            difference=difference,
            edges=edges,
            overlap=overlap.astype(np.uint8) * 255,
            sharpness_confidence=(sharpness_confidence * 65535.0).astype(np.uint16),
            confidence=(confidence * 65535.0).astype(np.uint16),
            reliable_mask=reliable_mask.astype(np.uint8) * 255,
            sharpness_difference=sharpness,
            disagreement=np.mean(difference, axis=2).astype(reference.dtype),
        )
        output_dir.mkdir(parents=True, exist_ok=False)
        for name, image in products.items():
            tifffile.imwrite(output_dir / f"{name}.tiff", image, compression="zlib")
        (output_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def analyze(reference_path, source_path, output_dir, *, max_dim=1200, min_confidence=0.5,
            robust_method="ransac", normalize=False):
    reference, source = decode(reference_path), decode(source_path)
    return analyze_arrays(reference, source, output_dir,
                          max_dim=max_dim, min_confidence=min_confidence,
                          robust_method=robust_method, normalize=normalize)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "source", "output_dir"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--max-dim", type=int, default=1200)
    parser.add_argument("--min-confidence", type=float, default=0.5)
    parser.add_argument("--robust", choices=("ransac", "magsac"), default="ransac")
    parser.add_argument("--normalize", action="store_true", help="Fit gain and offset for confidence diagnostics")
    args = parser.parse_args()
    print(json.dumps(analyze(args.reference, args.source, args.output_dir,
                             max_dim=args.max_dim, min_confidence=args.min_confidence,
                             robust_method=args.robust, normalize=args.normalize), indent=2))
