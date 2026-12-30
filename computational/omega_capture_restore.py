"""M031-M040 (OMG-HH-0301..0400): Complements omega_motion_blur, omega_temporal,
omega_spectral, omega_dark, and omega_hdr with missing host contracts for
motion windows, blur orientation, rolling-shutter screening, SNR scaling,
noise-normalized patch similarity, column FPN spectra, HDR clipping risk,
and exposure-invariant motion masking.

Leaves all existing module defaults untouched.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M031 / M032: Motion-safe capture & stable preview window
# ---------------------------------------------------------------------------

def motion_budget_ok(motion_px_per_sec, shutter_sec, *, max_blur_px=0.5):
    """Return True if projected shutter motion stays within max_blur_px."""
    if not (np.isfinite(motion_px_per_sec) and np.isfinite(shutter_sec) and np.isfinite(max_blur_px)):
        return False
    if motion_px_per_sec < 0.0 or shutter_sec <= 0.0 or max_blur_px <= 0.0:
        return False
    return float(motion_px_per_sec * shutter_sec) <= float(max_blur_px)


def stable_capture_window(recent_motion_px, *, max_motion_px=1.0, required_samples=3):
    """Return True when the last required_samples frames stay below max_motion_px."""
    arr = np.asarray(recent_motion_px, dtype=np.float64)
    if required_samples < 1 or arr.size < required_samples:
        return False
    tail = arr[-required_samples:]
    return bool(np.isfinite(tail).all() and np.all((tail >= 0.0) & (tail <= max_motion_px)))


# ---------------------------------------------------------------------------
# M033: Directional motion deblur diagnostics
# ---------------------------------------------------------------------------

def estimate_blur_orientation_deg(image):
    """Estimate dominant linear blur axis (angle orthogonal to dominant gradient) in [0, 180)."""
    arr = np.asarray(image, dtype=np.float64)
    if arr.ndim != 2 or min(arr.shape) < 4 or not np.isfinite(arr).all():
        raise ValueError("Expected finite 2D image >= 4x4")
    gy, gx = np.gradient(arr)
    gxx = float(np.mean(gx * gx))
    gyy = float(np.mean(gy * gy))
    gxy = float(np.mean(gx * gy))
    # Dominant gradient orientation
    grad_ang = 0.5 * np.arctan2(2.0 * gxy, gxx - gyy)
    # Blur direction is perpendicular to dominant surviving edge gradient
    blur_deg = (np.degrees(grad_ang) + 90.0) % 180.0
    return float(blur_deg)


def should_fallback_to_anchor(blur_length_px, *, max_deblur_px=8.0):
    """Fallback to unprocessed anchor when blur is too severe or non-finite."""
    if not np.isfinite(blur_length_px) or blur_length_px < 0.0:
        return True
    return float(blur_length_px) > float(max_deblur_px)


# ---------------------------------------------------------------------------
# M034: Rolling distortion screening
# ---------------------------------------------------------------------------

def fit_row_shift_profile(row_y, shifts_x):
    """Fit smooth linear row-dependent shift x(y) = slope * y + intercept."""
    y = np.asarray(row_y, dtype=np.float64)
    s = np.asarray(shifts_x, dtype=np.float64)
    if y.shape != s.shape or y.size < 2:
        raise ValueError("Expected matching row_y and shifts_x with >= 2 samples")
    valid = np.isfinite(y) & np.isfinite(s)
    if int(valid.sum()) < 2:
        raise ValueError("Insufficient finite row shift samples")
    slope, intercept = np.polyfit(y[valid], s[valid], 1)
    pred = slope * y[valid] + intercept
    rms = float(np.sqrt(np.mean((s[valid] - pred) ** 2)))
    return {"slope_px_per_row": float(slope), "intercept_px": float(intercept), "residual_rms_px": rms}


def row_warp_fold_safe(row_shifts_px, *, max_slope_px_per_row=0.5):
    """Reject row warps whose inter-row slope risks folding or excessive stretching."""
    arr = np.asarray(row_shifts_px, dtype=np.float64)
    if arr.ndim != 1 or arr.size < 2 or not np.isfinite(arr).all():
        return False
    diffs = np.abs(np.diff(arr))
    return bool(np.max(diffs) <= float(max_slope_px_per_row))


def global_vs_row_holdout_gain(global_rms_px, row_rms_px, *, min_improvement_px=0.05):
    """Return True only when row-aware model beats global model by min_improvement_px."""
    if not (np.isfinite(global_rms_px) and np.isfinite(row_rms_px)):
        return False
    return float(global_rms_px - row_rms_px) >= float(min_improvement_px)


# ---------------------------------------------------------------------------
# M035: Matched RAW noise stacking verification
# ---------------------------------------------------------------------------

def empirical_vs_theoretical_snr_gain(ref_noise_rms, fused_noise_rms, n_eff):
    """Compare empirical noise reduction ratio against sqrt(N_eff)."""
    if not (np.isfinite(ref_noise_rms) and np.isfinite(fused_noise_rms) and np.isfinite(n_eff)):
        raise ValueError("Inputs must be finite")
    if ref_noise_rms <= 0.0 or fused_noise_rms <= 0.0 or n_eff <= 0.0:
        raise ValueError("Inputs must be positive")
    empirical = float(ref_noise_rms / fused_noise_rms)
    theoretical = float(np.sqrt(n_eff))
    return {
        "empirical_gain": empirical,
        "theoretical_gain": theoretical,
        "efficiency": empirical / theoretical,
    }


# ---------------------------------------------------------------------------
# M036: Patch-based denoising helpers
# ---------------------------------------------------------------------------

def noise_normalized_patch_distance(patch_a, patch_b, noise_sigma):
    """Bias-corrected noise-normalized MSE distance max(0, MSE / sigma^2 - 2)."""
    a = np.asarray(patch_a, dtype=np.float64)
    b = np.asarray(patch_b, dtype=np.float64)
    if a.shape != b.shape or a.size == 0:
        raise ValueError("Patches must share non-empty shape")
    if not (np.isfinite(noise_sigma) and noise_sigma > 0.0):
        raise ValueError("noise_sigma must be positive finite")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return float("inf")
    mse = float(np.mean((a - b) ** 2))
    return max(0.0, mse / (float(noise_sigma) ** 2) - 2.0)


def select_similar_patches_safe(ref_patch, candidates, noise_sigma, *, max_dist=1.5):
    """Return indices of candidate patches passing noise-normalized similarity gate."""
    selected = []
    for idx, cand in enumerate(candidates):
        d = noise_normalized_patch_distance(ref_patch, cand, noise_sigma)
        if np.isfinite(d) and d <= max_dist:
            selected.append(idx)
    return selected


# ---------------------------------------------------------------------------
# M038: Banding and fixed-pattern noise
# ---------------------------------------------------------------------------

def fit_column_offsets_robust(flat, *, white=16383.0):
    """Estimate per-column median pedestal offsets from a uniform flat capture."""
    arr = np.asarray(flat, dtype=np.float64)
    if arr.ndim != 2 or min(arr.shape) < 4:
        raise ValueError("Expected 2D flat >= 4x4")
    masked = np.where(np.isfinite(arr) & (arr < white), arr, np.nan)
    global_med = float(np.nanmedian(masked))
    if not np.isfinite(global_med):
        raise ValueError("All samples invalid or clipped")
    col_meds = np.nanmedian(masked, axis=0)
    col_meds = np.where(np.isfinite(col_meds), col_meds, global_med)
    return col_meds - global_med


def band_noise_spectrum_ratio(before_1d, after_1d):
    """Compute RMS ratio (after / before) of row/column mean residuals."""
    b = np.asarray(before_1d, dtype=np.float64)
    a = np.asarray(after_1d, dtype=np.float64)
    if b.shape != a.shape or b.size == 0:
        raise ValueError("Expected matching non-empty 1D arrays")
    b_rms = float(np.sqrt(np.mean(b ** 2)))
    a_rms = float(np.sqrt(np.mean(a ** 2)))
    if b_rms <= 1e-12:
        return 1.0 if a_rms <= 1e-12 else float("inf")
    return a_rms / b_rms


# ---------------------------------------------------------------------------
# M039: Highlight-safe HDR capture planning
# ---------------------------------------------------------------------------

def channel_clipping_risk(mosaic, *, white=16383):
    """Measure clipped pixel fraction separately for each RGGB Bayer phase."""
    arr = np.asarray(mosaic)
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 2:
        raise ValueError("Expected 2D Bayer mosaic")
    phases = ("R", "G1", "G2", "B")
    out = {}
    for idx, (y, x) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = arr[y::2, x::2]
        out[phases[idx]] = float(np.mean(p >= white))
    return out


def recommend_hdr_bracket_ev(max_clip_frac, shadow_noise_ratio, *, clip_threshold=0.005, shadow_threshold=0.25):
    """Return conservative shutter bracket offsets in EV (0.0 = base only)."""
    offsets = [0.0]
    if np.isfinite(max_clip_frac) and max_clip_frac > clip_threshold:
        offsets.append(-2.0)
    if np.isfinite(shadow_noise_ratio) and shadow_noise_ratio > shadow_threshold:
        offsets.append(2.0)
    return sorted(offsets)


# ---------------------------------------------------------------------------
# M040: RAW HDR fusion diagnostics
# ---------------------------------------------------------------------------

def exposure_invariant_motion_mask(ref, src, *, grad_diff_thresh=0.15, eps=1e-3):
    """Mask motion using log-intensity gradient differences (exposure-invariant)."""
    a = np.log(np.maximum(np.asarray(ref, dtype=np.float64), eps))
    b = np.log(np.maximum(np.asarray(src, dtype=np.float64), eps))
    if a.shape != b.shape or a.ndim != 2 or min(a.shape) < 4:
        raise ValueError("Expected equal 2D arrays >= 4x4")
    agy, agx = np.gradient(a)
    bgy, bgx = np.gradient(b)
    diff = np.hypot(agx - bgx, agy - bgy)
    return diff > float(grad_diff_thresh)


def halo_transition_risk(fused, ref, *, edge_thresh=500.0, overshoot_thresh=100.0):
    """Flag pixels where extreme brightness transitions exhibit overshoot beyond ref."""
    f = np.asarray(fused, dtype=np.float64)
    r = np.asarray(ref, dtype=np.float64)
    if f.shape != r.shape or f.ndim != 2 or min(f.shape) < 4:
        raise ValueError("Expected equal 2D arrays >= 4x4")
    gy, gx = np.gradient(r)
    strong_edge = np.hypot(gx, gy) > float(edge_thresh)
    overshoot = np.abs(f - r) > float(overshoot_thresh)
    return strong_edge & overshoot
