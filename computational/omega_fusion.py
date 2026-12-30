"""M013-M015, M017-M020 (OMG-HH-0121..0150, 0161..0200): Super-resolution contracts,
robust restoration priors, multiscale fusion diagnostics, edge-directed demosaicing,
joint demosaicing/SR helpers, motion-aware fusion, and tiled processing utilities.
"""
from __future__ import annotations

from collections import OrderedDict
import math
import numpy as np


# ---------------------------------------------------------------------------
# M013: Super-resolution solver contracts (OMG-HH-0121..0130)
# ---------------------------------------------------------------------------

def latent_grid_shape(native_shape, scale_factor=1.0):
    """Return even latent grid shape for 1.0x (24MP), 1.414x (48MP), or 2.0x (96MP)."""
    if scale_factor not in (1.0, 1.414, 2.0):
        if not (np.isfinite(scale_factor) and 1.0 <= scale_factor <= 2.0):
            raise ValueError("scale_factor must be in [1.0, 2.0]")
    h, w = int(native_shape[0]), int(native_shape[1])
    oh = max(2, int(round(h * scale_factor)) & ~1)
    ow = max(2, int(round(w * scale_factor)) & ~1)
    return (oh, ow)


def enforce_nonnegative_radiance(image, *, max_value=None):
    """Clamp latent radiance to physically valid nonnegative bounds."""
    arr = np.asarray(image, dtype=np.float64)
    if max_value is not None:
        return np.clip(arr, 0.0, float(max_value))
    return np.maximum(arr, 0.0)


def well_conditioned_support_mask(support_counts, *, min_support=2):
    """Mask output cells with sufficient well-conditioned observations."""
    return np.asarray(support_counts) >= int(min_support)


# ---------------------------------------------------------------------------
# M014: Robust restoration priors (OMG-HH-0131..0140)
# ---------------------------------------------------------------------------

def charbonnier_weight(residual, sigma, *, eps=1e-3):
    """Charbonnier IRLS weight w = 1 / sqrt((r/sigma)^2 + eps^2)."""
    r = np.asarray(residual, dtype=np.float64)
    s = max(float(sigma), 1e-6)
    u = r / s
    return 1.0 / np.sqrt(u * u + eps * eps)


def huber_weight(residual, sigma, *, k=1.345):
    """Huber IRLS weight with cutoff k * sigma."""
    r = np.abs(np.asarray(residual, dtype=np.float64))
    cutoff = max(float(k) * float(sigma), 1e-6)
    return np.where(r <= cutoff, 1.0, cutoff / np.maximum(r, 1e-12))


def blank_chart_hallucination_rms(output, *, expected_constant=None):
    """Measure residual high-frequency RMS on a flat/blank chart."""
    arr = np.asarray(output, dtype=np.float64)
    if expected_constant is None:
        expected_constant = float(np.median(arr))
    return float(np.sqrt(np.mean((arr - expected_constant) ** 2)))


# ---------------------------------------------------------------------------
# M015: Multiscale burst fusion (OMG-HH-0141..0150)
# ---------------------------------------------------------------------------

def band_uncertainty_weights(uncertainties, thresholds):
    """Return [0, 1] per-band auxiliary weights given alignment uncertainty."""
    u = np.asarray(uncertainties, dtype=np.float64)
    t = np.asarray(thresholds, dtype=np.float64)
    if u.shape != t.shape:
        raise ValueError("uncertainties and thresholds must share shape")
    out = np.zeros_like(u)
    ok = np.isfinite(u) & np.isfinite(t) & (t > 0.0) & (u >= 0.0)
    out[ok] = np.clip(1.0 - u[ok] / t[ok], 0.0, 1.0)
    return out


def per_band_fusion_report(band_weights):
    """Summarize per-band auxiliary contribution fractions."""
    return {
        f"band_{i}": float(np.mean(np.asarray(w, dtype=np.float64)))
        for i, w in enumerate(band_weights)
    }


# ---------------------------------------------------------------------------
# M017: Single-frame demosaicing (OMG-HH-0161..0170)
# ---------------------------------------------------------------------------

def edge_directed_demosaic(mosaic, *, white=16383):
    """Conservative green-first edge-directed RGGB demosaic preserving saturated pixels."""
    arr = np.asarray(mosaic, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] < 4 or arr.shape[1] < 4 or arr.shape[0] % 2 or arr.shape[1] % 2:
        raise ValueError("Expected even 2D Bayer mosaic >= 4x4")
    h, w = arr.shape
    sat = arr >= white
    r = np.zeros((h, w), dtype=np.float64)
    g = np.zeros((h, w), dtype=np.float64)
    b = np.zeros((h, w), dtype=np.float64)

    # Copy known CFA samples
    g[0::2, 1::2] = arr[0::2, 1::2]
    g[1::2, 0::2] = arr[1::2, 0::2]
    r[0::2, 0::2] = arr[0::2, 0::2]
    b[1::2, 1::2] = arr[1::2, 1::2]

    pad = np.pad(arr, 1, mode="edge")
    # Interpolate G at R (0::2, 0::2) and B (1::2, 1::2) sites using H/V gradient choice
    for y0, x0 in ((0, 0), (1, 1)):
        up = pad[y0:y0 + h:2, x0 + 1:x0 + 1 + w:2]
        dn = pad[y0 + 2:y0 + 2 + h:2, x0 + 1:x0 + 1 + w:2]
        lt = pad[y0 + 1:y0 + 1 + h:2, x0:x0 + w:2]
        rt = pad[y0 + 1:y0 + 1 + h:2, x0 + 2:x0 + 2 + w:2]
        dv = np.abs(up - dn)
        dh = np.abs(lt - rt)
        gv = 0.5 * (up + dn)
        gh = 0.5 * (lt + rt)
        g_est = np.where(dh < dv, gh, np.where(dv < dh, gv, 0.5 * (gh + gv)))
        g[y0::2, x0::2] = np.where(sat[y0::2, x0::2], arr[y0::2, x0::2], g_est)

    # Bilinear R/B interpolation from same-color neighbors
    pad_r = np.pad(r, 1, mode="edge")
    pad_b = np.pad(b, 1, mode="edge")
    r[0::2, 1::2] = 0.5 * (pad_r[1:1 + h:2, 1:1 + w:2] + pad_r[1:1 + h:2, 3:3 + w:2])
    r[1::2, 0::2] = 0.5 * (pad_r[1:1 + h:2, 1:1 + w:2] + pad_r[3:3 + h:2, 1:1 + w:2])
    r[1::2, 1::2] = 0.25 * (
        pad_r[1:1 + h:2, 1:1 + w:2] + pad_r[1:1 + h:2, 3:3 + w:2]
        + pad_r[3:3 + h:2, 1:1 + w:2] + pad_r[3:3 + h:2, 3:3 + w:2]
    )
    b[1::2, 0::2] = 0.5 * (pad_b[2:2 + h:2, 0:w:2] + pad_b[2:2 + h:2, 2:2 + w:2])
    b[0::2, 1::2] = 0.5 * (pad_b[0:h:2, 2:2 + w:2] + pad_b[2:2 + h:2, 2:2 + w:2])
    b[0::2, 0::2] = 0.25 * (
        pad_b[0:h:2, 0:w:2] + pad_b[0:h:2, 2:2 + w:2]
        + pad_b[2:2 + h:2, 0:w:2] + pad_b[2:2 + h:2, 2:2 + w:2]
    )
    return np.clip(np.stack((r, g, b), axis=-1), 0.0, float(white))


# ---------------------------------------------------------------------------
# M018: Joint demosaicing and SR helpers (OMG-HH-0171..0180)
# ---------------------------------------------------------------------------

def color_sampling_density(shape):
    """Per-channel RGGB native sampling density counts."""
    h, w = int(shape[0]), int(shape[1])
    total = (h * w) // 4
    return {"R": total, "G": 2 * total, "B": total}


def joint_cfa_reprojection_residual(rgb, observed_mosaic):
    """Compute direct reprojection RMS residual between RGB latent and RGGB mosaic."""
    arr = np.asarray(rgb, dtype=np.float64)
    obs = np.asarray(observed_mosaic, dtype=np.float64)
    if arr.shape[:2] != obs.shape or arr.shape[2] != 3:
        raise ValueError("Expected RGB (H, W, 3) matching mosaic (H, W)")
    synth = np.empty_like(obs)
    synth[0::2, 0::2] = arr[0::2, 0::2, 0]
    synth[0::2, 1::2] = arr[0::2, 1::2, 1]
    synth[1::2, 0::2] = arr[1::2, 0::2, 1]
    synth[1::2, 1::2] = arr[1::2, 1::2, 2]
    return float(np.sqrt(np.mean((synth - obs) ** 2)))


def ill_conditioned_fallback(candidate, reference, support_mask):
    """Fallback to reference wherever support_mask is False."""
    return np.where(np.asarray(support_mask, dtype=bool), candidate, reference)


# ---------------------------------------------------------------------------
# M019: Motion-aware inverse fusion (OMG-HH-0181..0190)
# ---------------------------------------------------------------------------

def motion_masked_weights(base_weights, motion_mask, depth_jump_mask=None):
    """Zero out observation weights on moving or depth-boundary pixels."""
    w = np.asarray(base_weights, dtype=np.float64).copy()
    w[np.asarray(motion_mask, dtype=bool)] = 0.0
    if depth_jump_mask is not None:
        w[np.asarray(depth_jump_mask, dtype=bool)] = 0.0
    return w


def select_moving_object_source(sharpness_scores, valid_flags):
    """Pick sharpest valid frame index to render a moving object cleanly."""
    best_idx = 0
    best_score = -1.0
    for idx, (score, ok) in enumerate(zip(sharpness_scores, valid_flags)):
        if ok and np.isfinite(score) and float(score) > best_score:
            best_score = float(score)
            best_idx = idx
    return best_idx


# ---------------------------------------------------------------------------
# M020: Tiled inverse processing (OMG-HH-0191..0200)
# ---------------------------------------------------------------------------

def estimate_working_set_bytes(frame_shape, frame_count, *, bytes_per_pixel=2, overhead_factor=4.0):
    """Estimate peak working-set RAM in bytes before allocating latent tiles."""
    h, w = int(frame_shape[0]), int(frame_shape[1])
    if h <= 0 or w <= 0 or frame_count <= 0:
        raise ValueError("Dimensions and frame_count must be positive")
    return int(math.ceil(h * w * frame_count * bytes_per_pixel * overhead_factor))


def tile_halo_radius(max_shift_px, psf_sigma, *, min_halo=4):
    """Size halo margin from max warp and optical kernel support."""
    if not (np.isfinite(max_shift_px) and np.isfinite(psf_sigma)):
        raise ValueError("max_shift_px and psf_sigma must be finite")
    rad = int(math.ceil(abs(max_shift_px) + 3.0 * max(0.0, psf_sigma)))
    return max(int(min_halo), rad)


class BoundedLRUCache:
    """Bounded LRU cache for reusable sampling coefficients (M020)."""

    def __init__(self, max_items=16):
        if max_items < 1:
            raise ValueError("max_items must be >= 1")
        self.max_items = int(max_items)
        self._store: OrderedDict = OrderedDict()

    def get(self, key, default=None):
        if key not in self._store:
            return default
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key, value):
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        while len(self._store) > self.max_items:
            self._store.popitem(last=False)

    def __len__(self):
        return len(self._store)


def tile_boundary_continuity(tiled, reference, seam_mask):
    """Measure max and RMS difference across tile boundaries."""
    err = np.abs(np.asarray(tiled, dtype=np.float64) - np.asarray(reference, dtype=np.float64))
    mask = np.asarray(seam_mask, dtype=bool)
    if not np.any(mask):
        return {"seam_max_dn": 0.0, "seam_rms_dn": 0.0}
    s_err = err[mask]
    return {
        "seam_max_dn": float(s_err.max()),
        "seam_rms_dn": float(np.sqrt(np.mean(s_err ** 2))),
    }
