"""M003-M010 (OMG-HH-0021..0100): Universal handheld geometry, local registration,
parallax/depth boundaries, motion segmentation, overlap, and photometric alignment.

All functions are host-testable, deterministic, and leave existing defaults untouched.
"""
from __future__ import annotations

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# M003: Global translation (OMG-HH-0021..0030)
# ---------------------------------------------------------------------------

def subpixel_phase_translation(ref, src, *, window=True):
    """Estimate subpixel (dy, dx, response) via Hann-windowed phase correlation."""
    a = np.asarray(ref, dtype=np.float32)
    b = np.asarray(src, dtype=np.float32)
    if a.ndim != 2 or b.ndim != 2 or a.shape != b.shape or min(a.shape) < 8:
        raise ValueError("Expected equal-sized 2D arrays with min side >= 8")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("Input arrays contain non-finite values")
    if window:
        win = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
        (dx, dy), resp = cv2.phaseCorrelate(a * win, b * win)
    else:
        (dx, dy), resp = cv2.phaseCorrelate(a, b)
    if not (np.isfinite(dx) and np.isfinite(dy) and np.isfinite(resp)):
        return None
    return float(dy), float(dx), float(resp)


def forward_backward_translation_error(ref, src):
    """Return (fwd_dy, fwd_dx, bwd_dy, bwd_dx, fb_err_px) or None if unresolvable."""
    fwd = subpixel_phase_translation(ref, src)
    bwd = subpixel_phase_translation(src, ref)
    if fwd is None or bwd is None:
        return None
    err = float(np.hypot(fwd[0] + bwd[0], fwd[1] + bwd[1]))
    return {
        "fwd_yx": (fwd[0], fwd[1]),
        "bwd_yx": (bwd[0], bwd[1]),
        "fwd_response": fwd[2],
        "bwd_response": bwd[2],
        "fb_error_px": err,
    }


def translation_confidence(response, fb_error_px, *, min_response=0.05, max_fb_error=0.5):
    """Return bounded [0, 1] confidence for a translation estimate."""
    if not (np.isfinite(response) and np.isfinite(fb_error_px)):
        return 0.0
    if response < min_response or fb_error_px > max_fb_error:
        return 0.0
    r_term = np.clip((response - min_response) / max(1e-6, 1.0 - min_response), 0.0, 1.0)
    e_term = np.clip(1.0 - fb_error_px / max(1e-6, max_fb_error), 0.0, 1.0)
    return float(r_term * e_term)


# ---------------------------------------------------------------------------
# M004: Rotation and scale (OMG-HH-0031..0040)
# ---------------------------------------------------------------------------

def decompose_similarity(matrix):
    """Decompose a 2x3 or 3x3 similarity matrix into (scale, angle_deg, ty, tx)."""
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape not in ((2, 3), (3, 3)) or not np.isfinite(m).all():
        raise ValueError("Expected finite 2x3 or 3x3 matrix")
    a, b = m[0, 0], m[0, 1]
    c, d = m[1, 0], m[1, 1]
    det = a * d - b * c
    if det <= 0.0:
        raise ValueError("Reflection or degenerate similarity matrix")
    scale = float(np.sqrt(a * a + c * c))
    angle_deg = float(np.degrees(np.arctan2(c, a)))
    return {
        "scale": scale,
        "angle_deg": angle_deg,
        "translation_yx": (float(m[1, 2]), float(m[0, 2])),
        "determinant": float(det),
    }


def validate_similarity_bounds(matrix, *, min_scale=0.85, max_scale=1.18, max_angle_deg=15.0):
    """Return True if a similarity matrix lies within safe handheld bounds."""
    try:
        info = decompose_similarity(matrix)
    except ValueError:
        return False
    return (
        min_scale <= info["scale"] <= max_scale
        and abs(info["angle_deg"]) <= max_angle_deg
    )


# ---------------------------------------------------------------------------
# M005: Affine and projective alignment (OMG-HH-0041..0050)
# ---------------------------------------------------------------------------

def validate_homography(matrix, src_shape, *, max_cond=1e4):
    """Validate finiteness, positive determinant, conditioning, and z>0 corners."""
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape != (3, 3) or not np.isfinite(m).all():
        return False
    if abs(m[2, 2]) < 1e-12:
        return False
    m = m / m[2, 2]
    lin = m[:2, :2]
    if float(np.linalg.det(lin)) <= 1e-8:
        return False
    cond = float(np.linalg.cond(lin))
    if not np.isfinite(cond) or cond > max_cond:
        return False
    h, w = src_shape[:2]
    corners = np.array([[0.0, 0.0, 1.0], [w - 1.0, 0.0, 1.0], [0.0, h - 1.0, 1.0], [w - 1.0, h - 1.0, 1.0]])
    w_vals = corners @ m[2, :]
    return bool(np.all(w_vals > 1e-6))


def select_simplest_model(candidates, *, max_holdout_rms_px=0.25, complexity_order=("translation", "similarity", "affine", "homography")):
    """Pick the least complex transform meeting the spatial holdout residual limit.

    `candidates`: dict mapping model name -> {"holdout_rms_px": float, "valid": bool}
    """
    for name in complexity_order:
        info = candidates.get(name)
        if not info or not info.get("valid", False):
            continue
        rms = info.get("holdout_rms_px")
        if rms is not None and np.isfinite(rms) and float(rms) <= max_holdout_rms_px:
            return name
    return None


# ---------------------------------------------------------------------------
# M006: Local registration (OMG-HH-0051..0060)
# ---------------------------------------------------------------------------

def tiled_shift_field(ref, src, *, tile_size=64, min_response=0.05):
    """Estimate a grid of per-tile (dy, dx, response) translations on 2D images."""
    a = np.asarray(ref, dtype=np.float32)
    b = np.asarray(src, dtype=np.float32)
    if a.ndim != 2 or b.ndim != 2 or a.shape != b.shape or tile_size < 16:
        raise ValueError("Expected equal 2D arrays and tile_size >= 16")
    h, w = a.shape
    rows = h // tile_size
    cols = w // tile_size
    shifts = np.full((rows, cols, 2), np.nan, dtype=np.float64)
    responses = np.zeros((rows, cols), dtype=np.float64)
    for r in range(rows):
        for c in range(cols):
            y0, x0 = r * tile_size, c * tile_size
            res = subpixel_phase_translation(
                a[y0:y0 + tile_size, x0:x0 + tile_size],
                b[y0:y0 + tile_size, x0:x0 + tile_size],
            )
            if res is not None and res[2] >= min_response:
                shifts[r, c] = (res[0], res[1])
                responses[r, c] = res[2]
    return shifts, responses


def filter_consistent_shifts(shifts, *, max_mad_px=1.0):
    """Return boolean mask of finite tile shifts consistent with global median."""
    arr = np.asarray(shifts, dtype=np.float64)
    valid = np.isfinite(arr).all(axis=-1)
    if not np.any(valid):
        return np.zeros(arr.shape[:-1], dtype=bool)
    med = np.median(arr[valid], axis=0)
    dist = np.hypot(arr[..., 0] - med[0], arr[..., 1] - med[1])
    return valid & (dist <= max_mad_px)


# ---------------------------------------------------------------------------
# M007: Parallax and depth boundaries (OMG-HH-0061..0070)
# ---------------------------------------------------------------------------

def detect_parallax_discontinuities(shifts, *, jump_px=1.5):
    """Flag tiles where adjacent shift vectors jump by more than jump_px."""
    arr = np.asarray(shifts, dtype=np.float64)
    rows, cols = arr.shape[:2]
    flagged = np.zeros((rows, cols), dtype=bool)
    valid = np.isfinite(arr).all(axis=-1)
    for r in range(rows):
        for c in range(cols):
            if not valid[r, c]:
                flagged[r, c] = True
                continue
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and valid[nr, nc]:
                    if float(np.hypot(*(arr[r, c] - arr[nr, nc]))) > jump_px:
                        flagged[r, c] = True
                        break
    return flagged


def parallax_safe_mask(shifts, *, max_mad_px=1.0, jump_px=1.5):
    """Tiles that are finite, globally consistent, and free of jump boundaries."""
    return filter_consistent_shifts(shifts, max_mad_px=max_mad_px) & ~detect_parallax_discontinuities(shifts, jump_px=jump_px)


# ---------------------------------------------------------------------------
# M008: Motion segmentation (OMG-HH-0071..0080)
# ---------------------------------------------------------------------------

def segment_motion_mask(ref, aligned_src, *, noise_dn=6.0, k_sigma=4.0, valid_mask=None):
    """Identify moving pixels exceeding k_sigma * noise_dn absolute residual."""
    a = np.asarray(ref, dtype=np.float32)
    b = np.asarray(aligned_src, dtype=np.float32)
    if a.shape != b.shape:
        raise ValueError("Shape mismatch")
    if not (np.isfinite(noise_dn) and noise_dn > 0 and np.isfinite(k_sigma) and k_sigma > 0):
        raise ValueError("noise_dn and k_sigma must be positive finite numbers")
    diff = np.abs(a - b)
    if diff.ndim == 3:
        diff = diff.max(axis=-1)
    motion = diff > (k_sigma * noise_dn)
    if valid_mask is not None:
        motion = motion & np.asarray(valid_mask, dtype=bool)
    return motion


def motion_coverage_report(motion_mask):
    """Summarize fraction of frame flagged as moving."""
    m = np.asarray(motion_mask, dtype=bool)
    frac = float(m.mean()) if m.size else 0.0
    return {"moving_pixels": int(m.sum()), "total_pixels": int(m.size), "moving_fraction": frac}


# ---------------------------------------------------------------------------
# M009: Frame overlap and framing (OMG-HH-0081..0090)
# ---------------------------------------------------------------------------

def compute_overlap_mask(src_shape, transform, dst_shape):
    """Compute boolean valid-pixel overlap mask for a 2x3 or 3x3 transform."""
    m = np.asarray(transform, dtype=np.float64)
    if m.shape == (2, 3):
        m = np.vstack((m, [0.0, 0.0, 1.0]))
    if m.shape != (3, 3) or not np.isfinite(m).all():
        raise ValueError("Expected finite 2x3 or 3x3 transform")
    size = (int(dst_shape[1]), int(dst_shape[0]))
    ones = np.ones((int(src_shape[0]), int(src_shape[1])), dtype=np.float32)
    return cv2.warpPerspective(ones, m, size) >= 0.999


def framing_retention_score(overlap_mask, *, border_px=8):
    """Return (overall_overlap, border_retention) fractions."""
    m = np.asarray(overlap_mask, dtype=bool)
    if m.ndim != 2 or m.size == 0:
        return 0.0, 0.0
    overall = float(m.mean())
    b = max(1, min(border_px, min(m.shape) // 4 or 1))
    border = np.zeros_like(m)
    border[:b, :] = True
    border[-b:, :] = True
    border[:, :b] = True
    border[:, -b:] = True
    return overall, float(m[border].mean())


# ---------------------------------------------------------------------------
# M010: Photometric alignment (OMG-HH-0091..0100)
# ---------------------------------------------------------------------------

def fit_radiometric_gain_offset(ref, src, *, mask=None, white=16383.0, min_samples=16):
    """Robustly fit src -> ref linear mapping (gain, offset) excluding clipped pixels."""
    a = np.asarray(ref, dtype=np.float64)
    b = np.asarray(src, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError("Shape mismatch")
    valid = np.isfinite(a) & np.isfinite(b) & (a > 0.0) & (b > 0.0) & (a < white) & (b < white)
    if mask is not None:
        valid = valid & np.asarray(mask, dtype=bool)
    if int(valid.sum()) < min_samples:
        return None
    x = b[valid].ravel()
    y = a[valid].ravel()
    x_med = float(np.median(x))
    y_med = float(np.median(y))
    x_c = x - x_med
    denom = float(np.dot(x_c, x_c))
    if denom < 1e-9:
        return {"gain": 1.0, "offset": y_med - x_med, "residual_rms": float(np.sqrt(np.mean((y - x) ** 2)))}
    gain = float(np.dot(x_c, y - y_med) / denom)
    if not np.isfinite(gain) or gain <= 0.0:
        return None
    offset = y_med - gain * x_med
    resid = y - (gain * x + offset)
    return {"gain": gain, "offset": float(offset), "residual_rms": float(np.sqrt(np.mean(resid ** 2)))}


def apply_radiometric_match(src, gain, offset, *, white=16383.0):
    """Apply linear gain/offset while preserving clipped >= white evidence."""
    arr = np.asarray(src, dtype=np.float64)
    if not (np.isfinite(gain) and gain > 0.0 and np.isfinite(offset)):
        raise ValueError("Invalid gain or offset")
    clipped = arr >= white
    matched = np.clip(arr * gain + offset, 0.0, white)
    matched[clipped] = arr[clipped]
    return matched


def aperture_compatible(aperture_a, aperture_b, *, rel_tol=0.02):
    """Return True if two f-numbers match within rel_tol (M010 guard)."""
    if not (np.isfinite(aperture_a) and np.isfinite(aperture_b) and aperture_a > 0 and aperture_b > 0):
        return False
    return abs(aperture_a - aperture_b) <= max(aperture_a, aperture_b) * rel_tol


# ---------------------------------------------------------------------------
# End-to-end pixel-based registration (Sprint 3)
# ---------------------------------------------------------------------------

def _prepare_reg_pair(ref, src):
    a = np.asarray(ref, dtype=np.float32)
    b = np.asarray(src, dtype=np.float32)
    if a.ndim != 2 or b.ndim != 2 or a.shape != b.shape or min(a.shape) < 32:
        raise ValueError("Expected equal-sized 2D arrays with min side >= 32")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("Input arrays contain non-finite values")
    a_std = float(a.std())
    b_std = float(b.std())
    if a_std < 1e-5 or b_std < 1e-5:
        return None, None
    a_norm = (a - float(a.mean())) / a_std
    b_norm = (b - float(b.mean())) / b_std
    return a_norm, b_norm


def _to_u8(img_norm):
    clipped = np.clip(img_norm * 40.0 + 128.0, 0.0, 255.0)
    return clipped.astype(np.uint8)


def _overlap_fraction(shape, H_3x3):
    h, w = shape
    xs = np.linspace(0, w - 1, 16)
    ys = np.linspace(0, h - 1, 16)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel(), np.ones(gx.size)], axis=0)
    warped = H_3x3 @ pts
    denom = warped[2, :]
    if np.any(np.abs(denom) < 1e-6):
        return 0.0
    wx = warped[0, :] / denom
    wy = warped[1, :] / denom
    inside = (wx >= 0.0) & (wx <= w - 1.0) & (wy >= 0.0) & (wy <= h - 1.0)
    return float(inside.mean())


def _match_features(ref_norm, src_norm, *, max_features=800):
    u8_ref = _to_u8(ref_norm)
    u8_src = _to_u8(src_norm)
    detector = cv2.AKAZE_create()
    kp1, des1 = detector.detectAndCompute(u8_ref, None)
    kp2, des2 = detector.detectAndCompute(u8_src, None)
    if des1 is None or des2 is None or len(kp1) < 8 or len(kp2) < 8:
        orb = cv2.ORB_create(nfeatures=max_features)
        kp1, des1 = orb.detectAndCompute(u8_ref, None)
        kp2, des2 = orb.detectAndCompute(u8_src, None)
    if des1 is None or des2 is None or len(kp1) < 6 or len(kp2) < 6:
        return None, None
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    matches = bf.knnMatch(des1, des2, k=2)
    good = []
    for pair in matches:
        if len(pair) == 2 and pair[0].distance < 0.78 * pair[1].distance:
            good.append(pair[0])
    if len(good) < 6:
        return None, None
    pts_ref = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    pts_src = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    return pts_ref, pts_src


def estimate_translation_from_pixels(ref, src, *, max_shift=48.0, min_response=0.05):
    """Estimate 2D translation (src -> ref) directly from pixels."""
    a_norm, b_norm = _prepare_reg_pair(ref, src)
    if a_norm is None:
        return None
    fb = forward_backward_translation_error(a_norm, b_norm)
    if fb is None:
        return None
    dy, dx = fb["fwd_yx"]
    if max(abs(dy), abs(dx)) > max_shift:
        return None
    warp = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 1e-4)
    try:
        cc, warp = cv2.findTransformECC(a_norm, b_norm, warp, cv2.MOTION_TRANSLATION, criteria)
        dx, dy = -float(warp[0, 2]), -float(warp[1, 2])
    except cv2.error:
        cc = float(fb["fwd_response"])
    H = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy], [0.0, 0.0, 1.0]], dtype=np.float64)
    conf = translation_confidence(max(float(cc), fb["fwd_response"]), fb["fb_error_px"], min_response=min_response)
    return {
        "model": "translation",
        "matrix": H,
        "shift_yx": (float(dy), float(dx)),
        "confidence": float(conf),
        "fb_error_px": float(fb["fb_error_px"]),
        "overlap_fraction": _overlap_fraction(a_norm.shape, H),
    }


def estimate_similarity_from_pixels(ref, src, *, min_inliers=6):
    """Estimate 2D similarity (scale, rotation, translation) directly from pixels."""
    a_norm, b_norm = _prepare_reg_pair(ref, src)
    if a_norm is None:
        return None
    pts_ref, pts_src = _match_features(a_norm, b_norm)
    if pts_ref is None:
        return None
    M, inliers = cv2.estimateAffinePartial2D(
        pts_src, pts_ref, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=2000
    )
    if M is None or inliers is None or int(inliers.sum()) < min_inliers:
        return None
    try:
        info = decompose_similarity(M)
    except ValueError:
        return None
    if not validate_similarity_bounds(M, min_scale=0.70, max_scale=1.40, max_angle_deg=25.0):
        return None
    cc = float(inliers.sum()) / max(len(pts_ref), 1)
    H = np.vstack([M.astype(np.float64), [0.0, 0.0, 1.0]])
    return {
        "model": "similarity",
        "matrix": H,
        "scale": float(info["scale"]),
        "angle_deg": float(info["angle_deg"]),
        "shift_yx": info["translation_yx"],
        "inliers": int(inliers.sum()),
        "confidence": float(np.clip(cc, 0.0, 1.0)),
        "overlap_fraction": _overlap_fraction(a_norm.shape, H),
    }


def estimate_affine_from_pixels(ref, src, *, min_inliers=8):
    """Estimate 2D affine transformation directly from pixels."""
    a_norm, b_norm = _prepare_reg_pair(ref, src)
    if a_norm is None:
        return None
    pts_ref, pts_src = _match_features(a_norm, b_norm)
    if pts_ref is None:
        return None
    M, inliers = cv2.estimateAffine2D(
        pts_src, pts_ref, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=2000
    )
    if M is None or inliers is None or int(inliers.sum()) < min_inliers:
        return None
    det = float(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0])
    if det <= 0.2 or det >= 5.0:
        return None
    cc = float(inliers.sum()) / max(len(pts_ref), 1)
    H = np.vstack([M.astype(np.float64), [0.0, 0.0, 1.0]])
    return {
        "model": "affine",
        "matrix": H,
        "inliers": int(inliers.sum()),
        "confidence": float(np.clip(cc, 0.0, 1.0)),
        "overlap_fraction": _overlap_fraction(a_norm.shape, H),
    }


def _valid_homography(H):
    m = np.asarray(H, dtype=np.float64)
    if m.shape != (3, 3) or not np.isfinite(m).all():
        return False
    det = float(np.linalg.det(m))
    if abs(det) < 1e-4 or abs(det) > 1e4:
        return False
    if np.linalg.cond(m) > 1e5:
        return False
    return True


def estimate_homography_from_pixels(ref, src, *, min_inliers=10):
    """Estimate 3x3 homography directly from pixels."""
    a_norm, b_norm = _prepare_reg_pair(ref, src)
    if a_norm is None:
        return None
    pts_ref, pts_src = _match_features(a_norm, b_norm)
    if pts_ref is None:
        return None
    H, inliers = cv2.findHomography(pts_src, pts_ref, cv2.RANSAC, 3.0)
    if H is None or inliers is None or int(inliers.sum()) < min_inliers:
        return None
    if not _valid_homography(H):
        return None
    cc = float(inliers.sum()) / max(len(pts_ref), 1)
    return {
        "model": "homography",
        "matrix": H.astype(np.float64),
        "inliers": int(inliers.sum()),
        "confidence": float(np.clip(cc, 0.0, 1.0)),
        "overlap_fraction": _overlap_fraction(a_norm.shape, H.astype(np.float64)),
    }


def estimate_registration_auto(ref, src, *, model_hint=None):
    """End-to-end pixel-based registration with optional model hint."""
    if model_hint == "translation":
        return estimate_translation_from_pixels(ref, src)
    if model_hint == "similarity":
        return estimate_similarity_from_pixels(ref, src)
    if model_hint == "affine":
        return estimate_affine_from_pixels(ref, src)
    if model_hint == "homography":
        return estimate_homography_from_pixels(ref, src)
    for fn in (
        estimate_homography_from_pixels,
        estimate_affine_from_pixels,
        estimate_similarity_from_pixels,
        estimate_translation_from_pixels,
    ):
        res = fn(ref, src)
        if res is not None and res["confidence"] >= 0.25 and res["overlap_fraction"] >= 0.35:
            return res
    return None


def estimate_local_displacement_and_masks(
    ref,
    src,
    *,
    fb_thresh_px=1.2,
    motion_thresh_px=1.5,
    weight_sigma_px=1.0,
):
    """Estimate dense local displacement, forward-backward occlusion, and motion/parallax masks from pixels."""
    a_norm, b_norm = _prepare_reg_pair(ref, src)
    if a_norm is None:
        return None
    u8_a = _to_u8(a_norm)
    u8_b = _to_u8(b_norm)
    flow_fwd = cv2.calcOpticalFlowFarneback(
        u8_a, u8_b, None, pyr_scale=0.5, levels=3, winsize=15, iterations=3, poly_n=5, poly_sigma=1.2, flags=0
    )
    flow_bwd = cv2.calcOpticalFlowFarneback(
        u8_b, u8_a, None, pyr_scale=0.5, levels=3, winsize=15, iterations=3, poly_n=5, poly_sigma=1.2, flags=0
    )
    fb_err = np.hypot(flow_fwd[..., 0] + flow_bwd[..., 0], flow_fwd[..., 1] + flow_bwd[..., 1])
    occlusion_mask = fb_err > fb_thresh_px

    # Robust global background displacement (median of non-occluded flow)
    valid_bg = ~occlusion_mask
    if int(valid_bg.sum()) < 16:
        med_dx, med_dy = 0.0, 0.0
    else:
        med_dx = float(np.median(flow_fwd[..., 0][valid_bg]))
        med_dy = float(np.median(flow_fwd[..., 1][valid_bg]))

    local_dev = np.hypot(flow_fwd[..., 0] - med_dx, flow_fwd[..., 1] - med_dy)
    motion_parallax_mask = (local_dev > motion_thresh_px) | occlusion_mask

    confidence_weights = np.exp(-0.5 * (local_dev / max(weight_sigma_px, 1e-6)) ** 2)
    confidence_weights[motion_parallax_mask] = 0.0

    return {
        "flow_fwd_xy": flow_fwd,
        "fb_error_px": fb_err,
        "global_shift_xy": (med_dx, med_dy),
        "local_deviation_px": local_dev,
        "occlusion_mask": occlusion_mask,
        "motion_parallax_mask": motion_parallax_mask,
        "confidence_weights": confidence_weights.astype(np.float32),
    }


