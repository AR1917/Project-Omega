"""M024-M030 (OMG-HH-0231..0300): RAW decoder integrity contracts, optical PSF
calibration, bounded deconvolution, Brown-Conrady distortion, lateral chromatic
aberration, lens shading/vignetting with variance capping, and focus breathing.

All functions are host-testable, deterministic, and leave existing defaults untouched.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M024: RAW decoder integrity (OMG-HH-0231..0240)
# ---------------------------------------------------------------------------

SUPPORTED_ARW_COMPRESSIONS = frozenset({"uncompressed_14bit", "sony_compressed_14bit"})


def check_row_strides(width, height, stride, buffer_length, *, bytes_per_sample=2):
    """Validate that row stride and total byte length cover the declared active area."""
    if min(width, height, stride, bytes_per_sample) <= 0 or buffer_length < 0:
        return False
    if stride < width:
        return False
    required = height * stride * bytes_per_sample
    return buffer_length >= required


def validate_phase_black_white(blacks, whites):
    """Validate 4-phase black and white calibration arrays against physical bounds."""
    if len(blacks) != 4 or len(whites) != 4:
        return False
    for b, w in zip(blacks, whites):
        if not (np.isfinite(b) and np.isfinite(w) and 0.0 <= b < w <= 65535.0):
            return False
    return True


def fuzz_raw_header_length(payload_len, min_header_bytes, expected_data_offset, expected_data_bytes):
    """Return True if a candidate RAW byte length is safe (no truncation/overflow)."""
    if min(min_header_bytes, expected_data_offset, expected_data_bytes) < 0 or payload_len < 0:
        return False
    if payload_len < min_header_bytes:
        return False
    return payload_len >= (expected_data_offset + expected_data_bytes)


def distinguish_raw_crop_dimensions(decoded_hw, crop_yx_hw):
    """Validate that crop (top, left, height, width) fits inside decoded (H, W)."""
    dh, dw = int(decoded_hw[0]), int(decoded_hw[1])
    top, left, ch, cw = (int(v) for v in crop_yx_hw)
    if dh <= 0 or dw <= 0 or ch <= 0 or cw <= 0 or top < 0 or left < 0:
        return {"valid": False, "decoded_hw": (dh, dw), "crop_hw": (ch, cw)}
    valid = (top + ch <= dh) and (left + cw <= dw)
    return {
        "valid": bool(valid),
        "decoded_hw": (dh, dw),
        "crop_hw": (ch, cw),
        "origin_yx": (top, left),
        "parity_yx": (top % 2, left % 2),
    }


def supported_compression_variant(variant):
    """Return True if compression variant is explicitly supported; else False."""
    return isinstance(variant, str) and variant in SUPPORTED_ARW_COMPRESSIONS


# ---------------------------------------------------------------------------
# M025: Optical PSF calibration (OMG-HH-0241..0250)
# ---------------------------------------------------------------------------

def estimate_lsf_from_esf(esf):
    """Compute normalized nonnegative 1D PSF/LSF from a monotonic edge-spread function."""
    e = np.asarray(esf, dtype=np.float64)
    if e.ndim != 1 or e.size < 4 or not np.isfinite(e).all():
        raise ValueError("Expected finite 1D ESF with >= 4 samples")
    lsf = np.maximum(np.diff(e), 0.0)
    total = float(lsf.sum())
    if total <= 1e-12:
        raise ValueError("Degenerate flat ESF")
    return lsf / total


def validate_psf_holdout_mtf(predicted_mtf, measured_mtf, *, max_abs_error=0.05):
    """Reject PSF calibration if holdout MTF prediction error exceeds tolerance."""
    p = np.asarray(predicted_mtf, dtype=np.float64)
    m = np.asarray(measured_mtf, dtype=np.float64)
    if p.shape != m.shape or p.size == 0 or not (np.isfinite(p).all() and np.isfinite(m).all()):
        return {"accepted": False, "max_error": float("inf")}
    max_err = float(np.max(np.abs(p - m)))
    return {"accepted": bool(max_err <= max_abs_error), "max_error": max_err}


# ---------------------------------------------------------------------------
# M026: Optical deconvolution (OMG-HH-0251..0260)
# ---------------------------------------------------------------------------

def regularized_wiener_deconv(image, psf, *, reg=1e-2, max_gain=4.0, white=None):
    """Bounded regularized Wiener restoration preserving clipped highlights as masked."""
    arr = np.asarray(image, dtype=np.float64)
    k = np.asarray(psf, dtype=np.float64)
    if arr.ndim != 2 or k.ndim != 2 or not (np.isfinite(arr).all() and np.isfinite(k).all()):
        raise ValueError("Expected finite 2D image and PSF")
    if not (np.isfinite(reg) and reg > 0.0 and np.isfinite(max_gain) and max_gain >= 1.0):
        raise ValueError("reg must be > 0 and max_gain >= 1")
    ksum = float(k.sum())
    if ksum <= 1e-12:
        raise ValueError("PSF sum must be positive")
    k = k / ksum
    pad = np.zeros_like(arr)
    kh, kw = k.shape
    pad[:kh, :kw] = k
    pad = np.roll(pad, shift=(-(kh // 2), -(kw // 2)), axis=(0, 1))
    otf = np.fft.rfft2(pad)
    denom = (np.abs(otf) ** 2) + reg
    filt = np.conj(otf) / denom
    # Bound inverse gain near OTF zeros
    mag = np.abs(filt)
    filt = np.where(mag > max_gain, filt * (max_gain / np.maximum(mag, 1e-12)), filt)
    restored = np.fft.irfft2(np.fft.rfft2(arr) * filt, s=arr.shape)
    if white is not None:
        sat = arr >= float(white)
        restored = np.clip(restored, 0.0, float(white))
        restored[sat] = arr[sat]
    return restored


def reject_uncorroborated_deconv(mtf_gain, chart_resolution_gain, max_overshoot, *, max_allowed_overshoot=0.05):
    """Reject deconvolution unless MTF gain is corroborated by resolution without excess ringing."""
    if not (np.isfinite(mtf_gain) and np.isfinite(chart_resolution_gain) and np.isfinite(max_overshoot)):
        return False
    if max_overshoot > max_allowed_overshoot:
        return False
    return (mtf_gain <= 1.0) or (chart_resolution_gain >= 1.0)


# ---------------------------------------------------------------------------
# M027: Lens distortion correction (OMG-HH-0261..0270)
# ---------------------------------------------------------------------------

def brown_conrady_distort_points(points_xy, *, k1=0.0, k2=0.0, p1=0.0, p2=0.0):
    """Apply Brown-Conrady radial + tangential distortion to normalized (x, y) coords."""
    pts = np.asarray(points_xy, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or not np.isfinite(pts).all():
        raise ValueError("Expected finite (N, 2) normalized coordinates")
    if not all(np.isfinite(c) for c in (k1, k2, p1, p2)):
        raise ValueError("Distortion coefficients must be finite")
    x, y = pts[:, 0], pts[:, 1]
    r2 = x * x + y * y
    radial = 1.0 + k1 * r2 + k2 * r2 * r2
    xd = x * radial + 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
    yd = y * radial + p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
    return np.stack((xd, yd), axis=-1)


def validate_lens_profile(profile_lens, observed_lens, *, focal_mm, cal_focal_range):
    """Reject mismatched lens identifiers or focal lengths outside calibration domain."""
    if not profile_lens or not observed_lens or profile_lens != observed_lens:
        return False
    lo, hi = float(cal_focal_range[0]), float(cal_focal_range[1])
    return bool(np.isfinite(focal_mm) and lo <= float(focal_mm) <= hi)


# ---------------------------------------------------------------------------
# M028: Chromatic aberration (OMG-HH-0271..0280)
# ---------------------------------------------------------------------------

def fit_lateral_ca_radial(radii, shifts_px, *, mask=None):
    """Fit linear radial scale coefficient s where shift(r) = s * r."""
    r = np.asarray(radii, dtype=np.float64)
    s = np.asarray(shifts_px, dtype=np.float64)
    if r.shape != s.shape or r.size < 2:
        raise ValueError("Expected matching radius and shift arrays with >= 2 samples")
    valid = np.isfinite(r) & np.isfinite(s)
    if mask is not None:
        valid = valid & np.asarray(mask, dtype=bool)
    if int(valid.sum()) < 2:
        return None
    rv, sv = r[valid], s[valid]
    denom = float(np.dot(rv, rv))
    if denom < 1e-12:
        return None
    scale = float(np.dot(rv, sv) / denom)
    resid = sv - scale * rv
    return {"radial_scale": scale, "residual_rms_px": float(np.sqrt(np.mean(resid ** 2)))}


def chroma_rms_reduction_ok(before_rms, after_rms, *, eps=1e-9):
    """Strict non-regression check: after chroma RMS must not exceed before."""
    if not (np.isfinite(before_rms) and np.isfinite(after_rms)):
        return False
    return float(after_rms) <= float(before_rms) + eps


# ---------------------------------------------------------------------------
# M029: Lens shading and vignetting (OMG-HH-0281..0290)
# ---------------------------------------------------------------------------

def fit_vignetting_radial_poly(flat, *, white=16383.0):
    """Fit smooth 2-term radial vignetting curve f(r^2) = 1 + c1*r^2 + c2*r^4 normalized at center."""
    arr = np.asarray(flat, dtype=np.float64)
    if arr.ndim != 2 or min(arr.shape) < 4:
        raise ValueError("Expected 2D flat field >= 4x4")
    h, w = arr.shape
    cy, cx = (h - 1.0) / 2.0, (w - 1.0) / 2.0
    y, x = np.indices((h, w), dtype=np.float64)
    r2 = ((y - cy) ** 2 + (x - cx) ** 2) / max(1.0, cy * cy + cx * cx)
    valid = np.isfinite(arr) & (arr > 0.0) & (arr < white)
    if int(valid.sum()) < 16:
        raise ValueError("Insufficient unclipped flat samples")
    center_mask = valid & (r2 < 0.05)
    center_ref = float(np.median(arr[center_mask] if np.any(center_mask) else arr[valid]))
    if center_ref <= 0.0:
        raise ValueError("Non-positive center flat reference")
    rel = arr[valid] / center_ref
    rv2 = r2[valid]
    design = np.stack((rv2, rv2 * rv2), axis=-1)
    coeffs, _, _, _ = np.linalg.lstsq(design, rel - 1.0, rcond=None)
    return {"c1": float(coeffs[0]), "c2": float(coeffs[1]), "center_ref": center_ref}


def apply_vignetting_with_variance_cap(image, c1, c2, *, max_gain=2.5, white=16383.0):
    """Apply radial gain correction capped at max_gain while preserving clipped pixels."""
    arr = np.asarray(image, dtype=np.float64)
    if arr.ndim != 2 or not (np.isfinite(c1) and np.isfinite(c2) and np.isfinite(max_gain) and max_gain >= 1.0):
        raise ValueError("Invalid vignetting parameters")
    h, w = arr.shape
    cy, cx = (h - 1.0) / 2.0, (w - 1.0) / 2.0
    y, x = np.indices((h, w), dtype=np.float64)
    r2 = ((y - cy) ** 2 + (x - cx) ** 2) / max(1.0, cy * cy + cx * cx)
    model = np.maximum(1.0 + c1 * r2 + c2 * r2 * r2, 1.0 / max_gain)
    gain = np.clip(1.0 / model, 1.0, max_gain)
    sat = arr >= white
    corrected = np.clip(arr * gain, 0.0, white)
    corrected[sat] = arr[sat]
    variance_scale = gain * gain
    return corrected, variance_scale


# ---------------------------------------------------------------------------
# M030: Focus breathing registration (OMG-HH-0291..0300)
# ---------------------------------------------------------------------------

def fit_focus_breathing_scale(focus_steps, measured_scales):
    """Fit linear apparent focal scaling across focus-distance steps."""
    steps = np.asarray(focus_steps, dtype=np.float64)
    scales = np.asarray(measured_scales, dtype=np.float64)
    if steps.shape != scales.shape or steps.size < 2:
        raise ValueError("Expected matching arrays with >= 2 samples")
    valid = np.isfinite(steps) & np.isfinite(scales) & (scales > 0.0)
    if int(valid.sum()) < 2:
        raise ValueError("Insufficient valid breathing calibration points")
    sv, fv = steps[valid], scales[valid]
    slope, intercept = np.polyfit(sv, fv, 1)
    pred = slope * sv + intercept
    rms = float(np.sqrt(np.mean((fv - pred) ** 2)))
    return {"slope": float(slope), "intercept": float(intercept), "residual_rms": rms}


def validate_breathing_residual(residual_rms, *, max_rms=0.005):
    """Return True if focus-breathing model residual is within tolerance."""
    return bool(np.isfinite(residual_rms) and 0.0 <= float(residual_rms) <= max_rms)
