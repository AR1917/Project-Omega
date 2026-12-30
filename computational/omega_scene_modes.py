"""M041, M044-M046, M052, M055-M057, M060 (OMG-HH-0401..0600): Host-testable
contracts and scene-mode helpers complementing omega_flash, omega_macro,
omega_peaking, omega_tracking, omega_lowlight, and omega_stars.

Leaves all existing module defaults untouched.
"""
from __future__ import annotations

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# M041: Exposure fusion rendering
# ---------------------------------------------------------------------------

def exposure_fusion_weights(images, *, sigma=0.2):
    """Compute normalized Mertens-style weights from contrast and well-exposedness."""
    if not images:
        raise ValueError("Need at least one image")
    weights = []
    denom = max(2.0 * sigma * sigma, 1e-6)
    for img in images:
        a = np.asarray(img, dtype=np.float64)
        if a.ndim != 3 or a.shape[2] != 3:
            raise ValueError("Expected RGB (H, W, 3) images")
        gray = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
        contrast = np.abs(cv2.Laplacian(gray.astype(np.float32), cv2.CV_32F)).astype(np.float64)
        well_exp = np.prod(np.exp(-((a - 0.5) ** 2) / denom), axis=-1)
        w = np.maximum(contrast * well_exp, 1e-6)
        weights.append(w)
    total = np.sum(weights, axis=0)
    return [w / total for w in weights]


def exposure_fusion_blend(images, *, sigma=0.2):
    """Blend normalized [0, 1] RGB images using exposure_fusion_weights."""
    ws = exposure_fusion_weights(images, sigma=sigma)
    out = np.zeros_like(np.asarray(images[0], dtype=np.float64))
    for img, w in zip(images, ws):
        out += np.asarray(img, dtype=np.float64) * w[..., None]
    return np.clip(out, 0.0, 1.0)


# ---------------------------------------------------------------------------
# M044 / M045: Focus map estimation & focus fusion compositing
# ---------------------------------------------------------------------------

def tenengrad_focus_map(gray, *, ksize=3):
    """Compute Tenengrad squared-gradient focus measure map."""
    g = np.asarray(gray, dtype=np.float32)
    if g.ndim != 2 or min(g.shape) < 4:
        raise ValueError("Expected 2D grayscale image >= 4x4")
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=ksize)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=ksize)
    return gx * gx + gy * gy


def composite_focus_stack(images, valid_masks=None, *, smooth_ksize=3):
    """Composite sharp pixels across aligned frames using smoothed Tenengrad labels."""
    if len(images) < 2:
        raise ValueError("Need at least two images")
    ref = np.asarray(images[0])
    scores = []
    for idx, img in enumerate(images):
        arr = np.asarray(img, dtype=np.float32)
        gray = arr.mean(axis=-1) if arr.ndim == 3 else arr
        sc = tenengrad_focus_map(gray)
        if valid_masks is not None and valid_masks[idx] is not None:
            sc = np.where(np.asarray(valid_masks[idx], dtype=bool), sc, -1.0)
        scores.append(sc)
    labels = np.argmax(np.stack(scores, axis=0), axis=0).astype(np.float32)
    if smooth_ksize >= 3 and smooth_ksize % 2 == 1:
        labels = cv2.medianBlur(labels.astype(np.uint8), smooth_ksize)
    labels = labels.astype(np.int32)
    out = ref.copy()
    for idx in range(1, len(images)):
        mask = labels == idx
        if valid_masks is not None and valid_masks[idx] is not None:
            mask = mask & np.asarray(valid_masks[idx], dtype=bool)
        out[mask] = np.asarray(images[idx])[mask]
    return out, labels


# ---------------------------------------------------------------------------
# M046: Joint focus, HDR, and SR support gate
# ---------------------------------------------------------------------------

def joint_mode_support_gate(focus_ok, hdr_ok, sampling_ok):
    """Select the highest jointly supported mode without unverified stacking."""
    if focus_ok and hdr_ok and sampling_ok:
        return "joint_focus_hdr_sr"
    if hdr_ok and sampling_ok:
        return "hdr_sr"
    if focus_ok and hdr_ok:
        return "focus_hdr"
    if focus_ok:
        return "focus_stack"
    if hdr_ok:
        return "hdr_merge"
    if sampling_ok:
        return "sr_or_raw_mean"
    return "reference_only"


# ---------------------------------------------------------------------------
# M052: Handheld night mode planning
# ---------------------------------------------------------------------------

def night_burst_plan(focal_mm, total_budget_sec, *, max_shutter_sec=0.25, max_frames=16):
    """Plan safe handheld night shutter and frame count within total_budget_sec."""
    if not (np.isfinite(focal_mm) and focal_mm > 0 and np.isfinite(total_budget_sec) and total_budget_sec > 0):
        raise ValueError("focal_mm and total_budget_sec must be positive finite")
    shutter = min(float(max_shutter_sec), 1.0 / float(focal_mm))
    frames = max(1, min(int(max_frames), int(total_budget_sec // max(shutter, 1e-6))))
    return {"shutter_sec": shutter, "frames": frames, "total_exposure_sec": shutter * frames}


# ---------------------------------------------------------------------------
# M055 / M056 / M057: Architecture, landscape, and portrait guards
# ---------------------------------------------------------------------------

def rectilinear_edge_continuity_ok(line_residuals_px, *, max_p95_px=0.5):
    """Verify straight-line residual p95 stays within max_p95_px."""
    r = np.asarray(line_residuals_px, dtype=np.float64)
    if r.size == 0 or not np.isfinite(r).all():
        return False
    return float(np.percentile(np.abs(r), 95)) <= float(max_p95_px)


def foliage_texture_retention_ratio(before_gray, after_gray):
    """Ratio of post/pre high-frequency gradient energy."""
    b = np.asarray(before_gray, dtype=np.float64)
    a = np.asarray(after_gray, dtype=np.float64)
    if b.shape != a.shape or b.ndim != 2 or min(b.shape) < 4:
        raise ValueError("Expected matching 2D grayscale images >= 4x4")
    b_e = float(np.mean(tenengrad_focus_map(b)))
    a_e = float(np.mean(tenengrad_focus_map(a)))
    if b_e <= 1e-12:
        return 1.0 if a_e <= 1e-12 else float("inf")
    return a_e / b_e


def portrait_skin_protect_mask(gray, *, low_grad=15.0, mid_lo=0.2, mid_hi=0.8):
    """Identify smooth mid-tone regions (e.g. skin) to protect from oversharpening."""
    g = np.asarray(gray, dtype=np.float64)
    if g.ndim != 2 or min(g.shape) < 4:
        raise ValueError("Expected 2D normalized [0, 1] grayscale image")
    gy, gx = np.gradient(g)
    grad = np.hypot(gx, gy)
    return (g >= mid_lo) & (g <= mid_hi) & (grad <= low_grad)


# ---------------------------------------------------------------------------
# M060: Long-exposure simulation duration accounting
# ---------------------------------------------------------------------------

def nd_effective_exposure_sec(durations_sec, accepted_flags):
    """Sum observed durations of accepted frames only."""
    if len(durations_sec) != len(accepted_flags):
        raise ValueError("durations_sec and accepted_flags must match length")
    total = 0.0
    for d, ok in zip(durations_sec, accepted_flags):
        if ok and np.isfinite(d) and float(d) > 0.0:
            total += float(d)
    return total
