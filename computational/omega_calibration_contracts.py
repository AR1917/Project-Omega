"""M021-M023 (OMG-HH-0201..0230): Additional host-testable sensor calibration
contracts complementing computational/omega_sensor_calibration.py.

Leaves omega_sensor_calibration.py and all production defaults untouched.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M021: Black level, row OB, drift, saturation, linearity, and metadata
# ---------------------------------------------------------------------------

def estimate_row_ob_offsets(ob_margins):
    """Estimate per-row pedestal offset from masked optical-black columns."""
    arr = np.asarray(ob_margins, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 2 or not np.isfinite(arr).all():
        raise ValueError("Expected finite 2D optical-black margin array >= 2x2")
    row_med = np.median(arr, axis=1)
    return row_med - float(np.median(row_med))


def black_drift_summary(exposures_s, isos, black_medians):
    """Summarize black pedestal drift across exposure durations and ISOs."""
    e = np.asarray(exposures_s, dtype=np.float64)
    i = np.asarray(isos, dtype=np.float64)
    b = np.asarray(black_medians, dtype=np.float64)
    if not (e.shape == i.shape == b.shape and b.size >= 2 and np.isfinite(b).all()):
        raise ValueError("Expected matching finite arrays with >= 2 samples")
    span = float(b.max() - b.min())
    return {
        "min_black_dn": float(b.min()),
        "max_black_dn": float(b.max()),
        "drift_span_dn": span,
        "mean_black_dn": float(b.mean()),
    }


def phase_saturation_stats(mosaic, *, white=16383):
    """Measure per-phase max code and saturation fraction."""
    arr = np.asarray(mosaic)
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 2:
        raise ValueError("Expected 2D Bayer mosaic")
    phases = ("R", "G1", "G2", "B")
    out = {}
    for idx, (y, x) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = arr[y::2, x::2]
        out[phases[idx]] = {
            "max_dn": float(np.max(p)),
            "sat_fraction": float(np.mean(p >= white)),
        }
    return out


def linearity_residual_flags(exposures_s, means, *, max_rel_err=0.03):
    """Fit proportional response through origin and flag nonlinear exposure points."""
    e = np.asarray(exposures_s, dtype=np.float64)
    m = np.asarray(means, dtype=np.float64)
    if e.shape != m.shape or e.size < 2 or np.any(e <= 0.0) or not (np.isfinite(e).all() and np.isfinite(m).all()):
        raise ValueError("Expected matching positive finite exposures and finite means")
    slope = float(np.dot(e, m) / np.dot(e, e))
    pred = slope * e
    rel_err = np.abs(m - pred) / np.maximum(np.abs(pred), 1e-9)
    return {
        "slope_dn_per_s": slope,
        "rel_errors": rel_err.tolist(),
        "nonlinear_flags": (rel_err > float(max_rel_err)).tolist(),
    }


def clipped_missing_mask(mosaic, *, white=16383):
    """Boolean mask marking visibly clipped samples to exclude during merge."""
    return np.asarray(mosaic) >= white


def calibration_metadata_record(serial, firmware, iso, shutter_s, *, temp_c=None):
    """Build explicit calibration provenance record."""
    if not serial or not firmware or not (np.isfinite(iso) and iso > 0) or not (np.isfinite(shutter_s) and shutter_s > 0):
        raise ValueError("serial, firmware, positive iso and shutter_s required")
    return {
        "serial": str(serial),
        "firmware": str(firmware),
        "iso": int(iso),
        "shutter_s": float(shutter_s),
        "temperature_c": None if temp_c is None else float(temp_c),
        "physical_verified": False,
    }


def dark_neutrality_and_highlight_color(dark_rgb_means, highlight_rgb_means, *, max_dark_spread_dn=2.0, max_hi_spread_rel=0.03):
    """Check dark channel neutrality and highlight color balance after correction."""
    d = np.asarray(dark_rgb_means, dtype=np.float64)
    h = np.asarray(highlight_rgb_means, dtype=np.float64)
    if d.shape != (3,) or h.shape != (3,) or not (np.isfinite(d).all() and np.isfinite(h).all()):
        raise ValueError("Expected finite 3-element RGB means")
    dark_spread = float(d.max() - d.min())
    hi_mean = max(float(h.mean()), 1e-9)
    hi_spread_rel = float((h.max() - h.min()) / hi_mean)
    return {
        "dark_spread_dn": dark_spread,
        "dark_neutral_ok": bool(dark_spread <= max_dark_spread_dn),
        "highlight_spread_rel": hi_spread_rel,
        "highlight_color_ok": bool(hi_spread_rel <= max_hi_spread_rel),
    }


# ---------------------------------------------------------------------------
# M022: Noise model confidence bands, correlations, compression error & weights
# ---------------------------------------------------------------------------

def validate_flat_pair_match(flat_a, flat_b, *, white=16383, max_rel_diff=0.005):
    """Confirm two uniform flat exposures are matched and unclipped."""
    a = np.asarray(flat_a, dtype=np.float64)
    b = np.asarray(flat_b, dtype=np.float64)
    if a.shape != b.shape or a.size == 0:
        return False
    if a.max() >= white or b.max() >= white:
        return False
    ma = float(np.mean(a))
    mb = float(np.mean(b))
    if ma <= 0.0 or mb <= 0.0:
        return False
    return abs(ma - mb) / max(ma, mb) <= float(max_rel_diff)


def parameter_confidence_band(values, *, z=1.96):
    """Compute symmetric z * SE confidence interval around sample mean."""
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size < 2:
        raise ValueError("Need at least two finite parameter samples")
    mean = float(np.mean(arr))
    se = float(np.std(arr, ddof=1) / np.sqrt(arr.size))
    half = float(z) * se
    return {"mean": mean, "se": se, "low": mean - half, "high": mean + half}


def temporal_lag1_correlation(frame_a, frame_b):
    """Pearson correlation between consecutive frames' zero-mean residuals."""
    a = np.asarray(frame_a, dtype=np.float64).ravel()
    b = np.asarray(frame_b, dtype=np.float64).ravel()
    if a.shape != b.shape or a.size < 2:
        raise ValueError("Expected matching arrays with >= 2 samples")
    ac = a - a.mean()
    bc = b - b.mean()
    denom = float(np.sqrt(np.dot(ac, ac) * np.dot(bc, bc)))
    if denom <= 1e-12:
        return 0.0
    return float(np.clip(np.dot(ac, bc) / denom, -1.0, 1.0))


def row_col_correlated_variance(residual_2d):
    """Separate row-correlated and column-correlated residual variance components."""
    arr = np.asarray(residual_2d, dtype=np.float64)
    if arr.ndim != 2 or min(arr.shape) < 2 or not np.isfinite(arr).all():
        raise ValueError("Expected finite 2D residual array >= 2x2")
    row_means = arr.mean(axis=1)
    col_means = arr.mean(axis=0)
    return {
        "row_var": float(np.var(row_means, ddof=1)),
        "col_var": float(np.var(col_means, ddof=1)),
        "total_var": float(np.var(arr, ddof=1)),
    }


def compression_error_variance(uncompressed, compressed):
    """Estimate variance added by lossy RAW compression."""
    u = np.asarray(uncompressed, dtype=np.float64)
    c = np.asarray(compressed, dtype=np.float64)
    if u.shape != c.shape or u.size < 2:
        raise ValueError("Expected matching arrays with >= 2 samples")
    diff = c - u
    return {"bias_dn": float(np.mean(diff)), "var_dn2": float(np.var(diff, ddof=1))}


def shot_read_inverse_variance_weights(signal, read_var, shot_gain):
    """Inverse-variance weights w = 1 / max(read_var + shot_gain * max(signal, 0), eps)."""
    s = np.maximum(np.asarray(signal, dtype=np.float64), 0.0)
    if not (np.isfinite(read_var) and read_var >= 0.0 and np.isfinite(shot_gain) and shot_gain >= 0.0):
        raise ValueError("read_var and shot_gain must be finite and >= 0")
    var = np.maximum(float(read_var) + float(shot_gain) * s, 1e-6)
    return 1.0 / var


def propagate_calibration_uncertainty_weight(base_weight, cal_rel_err):
    """Downweight observations proportionally to 1 / (1 + cal_rel_err^2)."""
    w = np.asarray(base_weight, dtype=np.float64)
    e = np.asarray(cal_rel_err, dtype=np.float64)
    return w / (1.0 + np.square(np.maximum(e, 0.0)))


# ---------------------------------------------------------------------------
# M023: Defect stability across ISO and exposure duration
# ---------------------------------------------------------------------------

def defect_stability_jaccard(mask_a, mask_b):
    """Jaccard overlap (IoU) measuring persistent defect stability across conditions."""
    a = np.asarray(mask_a, dtype=bool)
    b = np.asarray(mask_b, dtype=bool)
    if a.shape != b.shape:
        raise ValueError("Mask shape mismatch")
    union = int(np.sum(a | b))
    if union == 0:
        return 1.0
    inter = int(np.sum(a & b))
    return float(inter / union)
