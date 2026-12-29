"""Wave 3 computational RAW helpers (#4, #8, #10, #12, #14).

Host-testable, deterministic, non-destructive. No physical camera claims.
"""
import cv2
import numpy as np

from cfa_inverse import reconstruct
from raw_advanced import merge_hdr_brackets, temporal_ghost_mask
from raw_wave2 import estimate_in_frame_noise


def reconstruct_auto_noise(frames, shifts, *, white=16383, robust="huber", iterations=16):
    """Estimate noise std from frames[0] and run cfa_inverse.reconstruct (#4)."""
    sigma = estimate_in_frame_noise(frames[0], white=white)
    sigma = float(np.clip(sigma, 0.5, white * 0.25))
    return reconstruct(frames, shifts, white=white, noise_dn=sigma,
                       iterations=iterations, robust=robust), sigma


def suppress_green_fringing(rgb, *, strength=0.6):
    """Suppress bright green lateral-CA fringes on high-contrast edges (#8)."""
    if (rgb.ndim != 3 or rgb.shape[-1] != 3 or not 0.0 <= strength <= 1.0
            or not np.isfinite(rgb).all() or rgb.min() < 0):
        raise ValueError("Expected RGB image and strength in [0, 1]")
    out = rgb.astype(np.float32).copy()
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    max_val = float(np.iinfo(rgb.dtype).max) if rgb.dtype.kind in "ui" else (1. if rgb.max() <= 1. else float(rgb.max()))
    excess = np.maximum(g - np.maximum(r, b), 0.0)
    thresh = 0.08 * max_val
    mask = excess > thresh
    if np.any(mask):
        out[..., 1][mask] = np.clip(g[mask] - strength * (excess[mask] - thresh), 0.0, max_val)
    return (np.rint(np.clip(out,0,max_val)) if rgb.dtype.kind in "ui" else out).astype(rgb.dtype)


def merge_hdr_deghosted(frames, exposure_ratios, *, white=16383, black_level=0.0, noise_dn=6.0):
    """Exposure-bracketed linear HDR merge with motion ghost fallback to reference (#10)."""
    merged = merge_hdr_brackets(frames, exposure_ratios, white=white, black_level=black_level)
    ref = frames[0].astype(np.float64)
    ref_ratio = float(exposure_ratios[0])
    ghost_any = np.zeros(ref.shape, dtype=bool)
    for src, ratio in zip(frames[1:], exposure_ratios[1:]):
        scaled_src = np.clip((src.astype(np.float64) - black_level) * (ref_ratio / float(ratio)) + black_level,
                             0.0, white - 1.0)
        both_valid = (ref < white) & (src < white)
        ghost = temporal_ghost_mask(
            np.where(both_valid, ref, 0.0),
            np.where(both_valid, scaled_src, 0.0),
            noise_dn=noise_dn,
        )
        ghost_any |= ghost
    out = merged.copy()
    keep_ref = ghost_any & (frames[0] < white)
    out[keep_ref] = frames[0][keep_ref]
    return out, ghost_any


def reconstruct_clipped_highlights(mosaic, *, white=16383):
    """Propagate local unclipped green-to-R/B ratios at isolated clipped R/B sites (#12)."""
    if (mosaic.ndim != 2 or mosaic.dtype != np.uint16 or not 0 < white <= 65535
            or min(mosaic.shape) < 2 or any(n%2 for n in mosaic.shape)):
        raise ValueError("Expected uint16 2D RGGB mosaic")
    out = mosaic.astype(np.float64).copy()
    g1 = out[0::2, 1::2]
    g2 = out[1::2, 0::2]
    g_mean = 0.5 * (g1 + g2)
    g_ok = (g1 < white) & (g2 < white)
    for ry, rx in ((0, 0), (1, 1)):
        ch = out[ry::2, rx::2]
        clipped = (ch >= white) & g_ok
        if not np.any(clipped):
            continue
        valid_both = (ch < white) & g_ok & (g_mean > 1.0)
        if np.any(valid_both):
            ratio = float(np.median(ch[valid_both] / g_mean[valid_both]))
            ratio = float(np.clip(ratio, 0.25, 4.0))
            ch[clipped] = np.clip(g_mean[clipped] * ratio, 0.0, white - 1.0)
            out[ry::2, rx::2] = ch
    return np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)


def suppress_moire_cfa(mosaic, *, strength=0.35, white=16383):
    """Gentle high-frequency color-difference damping on unclipped CFA sites (#14)."""
    if (mosaic.ndim != 2 or mosaic.dtype != np.uint16 or not 0 < white <= 65535
            or not 0.0 <= strength <= 1.0):
        raise ValueError("Invalid moire suppression inputs")
    out = mosaic.astype(np.float32).copy()
    for ry, rx in ((0, 0), (1, 1)):
        sub = out[ry::2, rx::2]
        smooth = cv2.GaussianBlur(sub, (3, 3), 0.7)
        valid = sub < white
        sub[valid] = (1.0 - strength) * sub[valid] + strength * smooth[valid]
        out[ry::2, rx::2] = sub
    return np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)
