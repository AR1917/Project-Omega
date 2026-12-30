"""M011, M012, M016 (OMG-HH-0101..0120, 0151..0160): Subpixel sampling diversity,
CFA forward-model verification, and resolution-confidence diagnostics.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M011: Subpixel sampling diversity (OMG-HH-0101..0110)
# ---------------------------------------------------------------------------

def phase_occupancy_histogram(shifts_yx, *, bins=4):
    """Build 2D fractional-phase occupancy histogram across modulo-1 subpixel shifts."""
    if bins < 2:
        raise ValueError("bins must be >= 2")
    hist = np.zeros((bins, bins), dtype=np.int32)
    for dy, dx in shifts_yx:
        if not (np.isfinite(dy) and np.isfinite(dx)):
            continue
        fy = float(dy) % 1.0
        fx = float(dx) % 1.0
        by = min(bins - 1, int(fy * bins))
        bx = min(bins - 1, int(fx * bins))
        hist[by, bx] += 1
    return hist


def effective_sample_count(weights):
    """Kish effective sample count N_eff = (sum w)^2 / sum(w^2)."""
    w = np.asarray(weights, dtype=np.float64)
    w = w[np.isfinite(w) & (w > 0.0)]
    if w.size == 0:
        return 0.0
    s = float(w.sum())
    sq = float(np.dot(w, w))
    return (s * s / sq) if sq > 0.0 else 0.0


def deduplicate_shifts(shifts_yx, *, tol_px=0.05):
    """Filter out repeated identical shifts so they earn no extra resolution credit."""
    unique = []
    for dy, dx in shifts_yx:
        if not (np.isfinite(dy) and np.isfinite(dx)):
            continue
        if all(np.hypot(dy - uy, dx - ux) > tol_px for uy, ux in unique):
            unique.append((float(dy), float(dx)))
    return unique


def operator_condition_bound(matrix):
    """Compute singular-value condition number bound (inf if singular)."""
    m = np.asarray(matrix, dtype=np.float64)
    if m.ndim != 2 or m.size == 0 or not np.isfinite(m).all():
        return float("inf")
    svals = np.linalg.svd(m, compute_uv=False)
    if svals.size == 0 or svals[-1] <= 1e-12:
        return float("inf")
    return float(svals[0] / svals[-1])


def aliasing_risk_score(shifts_yx, *, bins=4):
    """Estimate [0, 1] aliasing risk (1.0 when offsets collapse onto one axis/point)."""
    hist = phase_occupancy_histogram(deduplicate_shifts(shifts_yx), bins=bins)
    occ = float(np.count_nonzero(hist))
    return float(np.clip(1.0 - occ / float(bins * bins), 0.0, 1.0))


def missing_offset_directions(shifts_yx):
    """Return suggested half-pixel offset directions not yet covered."""
    targets = [(0.0, 0.0), (0.0, 0.5), (0.5, 0.0), (0.5, 0.5)]
    unique = deduplicate_shifts(shifts_yx, tol_px=0.1)
    missing = []
    for ty, tx in targets:
        covered = any(
            np.hypot(((dy - ty + 0.5) % 1.0) - 0.5, ((dx - tx + 0.5) % 1.0) - 0.5) < 0.2
            for dy, dx in unique
        )
        if not covered:
            missing.append((ty, tx))
    return missing


def qualify_resolution_mode(shifts_yx, *, min_unique=4, max_aliasing_risk=0.75):
    """Return qualified mode label: '24mp_native', '48mp_candidate', or '96mp_candidate'."""
    unique = deduplicate_shifts(shifts_yx)
    risk = aliasing_risk_score(unique)
    if len(unique) >= max(min_unique, 4) and risk <= max_aliasing_risk:
        if len(unique) >= 9 and risk <= 0.45:
            return "96mp_candidate"
        return "48mp_candidate"
    return "24mp_native"


# ---------------------------------------------------------------------------
# M012: CFA forward model (OMG-HH-0111..0120)
# ---------------------------------------------------------------------------

def area_psf_kernel(sigma, *, radius=None):
    """Separable discrete Gaussian PSF kernel normalized to unit sum."""
    if not np.isfinite(sigma) or sigma < 0.0:
        raise ValueError("sigma must be finite and >= 0")
    if sigma == 0.0:
        return np.array([1.0], dtype=np.float64)
    rad = max(1, int(np.ceil(2.5 * sigma))) if radius is None else int(radius)
    offsets = np.arange(-rad, rad + 1, dtype=np.float64)
    k = np.exp(-0.5 * (offsets / sigma) ** 2)
    return k / k.sum()


def channel_black_white_normalize(mosaic, blacks, whites):
    """Normalize 4 Bayer phases independently using per-channel black & white levels."""
    arr = np.asarray(mosaic, dtype=np.float64)
    if arr.ndim != 2 or len(blacks) != 4 or len(whites) != 4:
        raise ValueError("Expected 2D mosaic and 4-element blacks/whites")
    out = np.empty_like(arr)
    for idx, (y, x) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        b = float(blacks[idx])
        w = float(whites[idx])
        if not (np.isfinite(b) and np.isfinite(w) and w > b):
            raise ValueError("Each channel requires finite white > black")
        out[y::2, x::2] = np.clip((arr[y::2, x::2] - b) / (w - b), 0.0, 1.0)
    return out


def adjoint_inner_product_check(forward_fn, adjoint_fn, shape_in, shape_out, *, seed=17, rtol=1e-6):
    """Verify <A x, y> == <x, A^T y> numerically."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=shape_in)
    y = rng.normal(size=shape_out)
    ax = np.asarray(forward_fn(x), dtype=np.float64)
    aty = np.asarray(adjoint_fn(y), dtype=np.float64)
    lhs = float(np.sum(ax * y))
    rhs = float(np.sum(x * aty))
    denom = max(1.0, abs(lhs), abs(rhs))
    rel_err = abs(lhs - rhs) / denom
    return {"lhs": lhs, "rhs": rhs, "rel_error": rel_err, "passed": bool(rel_err <= rtol)}


# ---------------------------------------------------------------------------
# M016: Resolution confidence (OMG-HH-0151..0160)
# ---------------------------------------------------------------------------

def effective_nyquist_bound(n_eff, *, base_nyquist=0.5):
    """Conservative local effective Nyquist bound (cycles / native pixel)."""
    if not np.isfinite(n_eff) or n_eff <= 1.0:
        return float(base_nyquist)
    # Bounded theoretical ceiling <= 2x native Nyquist
    return float(base_nyquist * min(2.0, np.sqrt(n_eff)))


def detect_oversharpen_ringing(image, truth=None, *, max_overshoot_frac=0.05):
    """Measure overshoot ratio relative to local range (flags oversharpening)."""
    arr = np.asarray(image, dtype=np.float64)
    if truth is not None:
        ref = np.asarray(truth, dtype=np.float64)
        span = max(1e-6, float(ref.max() - ref.min()))
        overshoot = max(0.0, float(arr.max() - ref.max()), float(ref.min() - arr.min()))
        ratio = overshoot / span
    else:
        lo, hi = np.percentile(arr, [1, 99])
        span = max(1e-6, float(hi - lo))
        overshoot = max(0.0, float(arr.max() - hi), float(lo - arr.min()))
        ratio = overshoot / span
    return {"overshoot_ratio": float(ratio), "flagged": bool(ratio > max_overshoot_frac)}


def tile_resolution_confidence(n_eff, reg_cov_px, psf_sigma, *, max_cov_px=0.25):
    """Combine N_eff, registration covariance, and PSF sigma into [0, 1] confidence."""
    if not (np.isfinite(n_eff) and np.isfinite(reg_cov_px) and np.isfinite(psf_sigma)):
        return 0.0
    if reg_cov_px > max_cov_px or n_eff < 1.0:
        return 0.0
    s_term = np.clip((n_eff - 1.0) / 3.0, 0.0, 1.0)
    r_term = np.clip(1.0 - reg_cov_px / max(1e-6, max_cov_px), 0.0, 1.0)
    p_term = np.clip(1.0 / (1.0 + max(0.0, psf_sigma)), 0.0, 1.0)
    return float(s_term * r_term * p_term)


def verified_mode_coverage(confidence_map, *, threshold=0.5):
    """Percent of frame tiles meeting verified high-resolution evidence threshold."""
    m = np.asarray(confidence_map, dtype=np.float64)
    if m.size == 0:
        return 0.0
    return float(np.mean(np.isfinite(m) & (m >= threshold)))


def analyze_cfa_sampling(shifts_yx, weights, *, max_condition=10., bin_count=4):
    """Assess local phase diversity for exactly four ordered Bayer lattices.

    Weights has shape (tiles, frames, 4) with zero for unsupported
    observations. This diagnostic models geometry only, excluding optical
    bandwidth, interpolation, and actual detail recovery.
    """
    shifts = np.asarray(shifts_yx, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if (shifts.ndim != 2 or shifts.shape[1] != 2 or not len(shifts)
            or weights.ndim != 3 or weights.shape[1:] != (len(shifts), 4)
            or not np.isfinite(shifts).all() or not np.isfinite(weights).all()
            or np.any((weights < 0)|(weights > 1))
            or not np.isfinite(max_condition) or max_condition < 1
            or type(bin_count) is not int or not 2 <= bin_count <= 16):
        raise ValueError("Expected shifts and finite per-tile Bayer support in [0,1]")
    # Same-phase sensor samples are two pixels apart along both axes.
    phases = np.mod(shifts/2, 1)
    frequencies = np.array([[0,0],[0,1],[1,0],[1,1]])
    design = np.exp(2j*np.pi*(phases@frequencies.T))

    def singular(indices, weight):
        return np.linalg.svd(design[indices]*np.sqrt(weight[indices,None]),compute_uv=False)

    tiles = []
    for support in weights:
        planes = []
        for weight in support.T:
            indices = sorted(np.flatnonzero(weight),key=lambda i:(-weight[i],i))
            unique = []
            for i in indices:
                if all(np.linalg.norm((phases[i]-phases[j]+.5)%1-.5) > .025 for j in unique):
                    unique.append(i)
            selected = []
            remaining = unique.copy()
            while remaining and len(selected)<4:
                def score(i):
                    s = singular(selected+[i],weight)
                    return int((s>1e-8).sum()), s[-1]/s[0], weight[i]
                best = max(remaining,key=score)
                selected.append(best)
                remaining.remove(best)
            s = singular(selected,weight) if selected else []
            condition = float(s[0]/s[-1]) if len(s)==4 and s[-1]>1e-8 else None
            hist = phase_occupancy_histogram(phases[unique],bins=bin_count)
            planes.append(dict(unique_frames=len(unique), selected_frames=list(map(int,selected)),
                               effective_frames=effective_sample_count(weight[unique]),
                               occupancy=hist.tolist(), singular_values=list(map(float,s)),
                               condition=condition, supported=condition is not None and condition<=max_condition))
        tiles.append(dict(planes=planes, geometry_support=all(p["supported"] for p in planes)))
    return dict(schema=1, model="four_frequency_same_phase_geometry",
                resolution_verified=False, tiles=tiles)
