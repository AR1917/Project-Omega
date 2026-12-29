"""Wave 2 computational RAW quality helpers (#4, #8, #12, #13, #15).

Host-testable, deterministic, non-destructive. No physical camera claims.
"""
import numpy as np


def estimate_in_frame_noise(mosaic, *, white=16383, flat_percentile=90.0):
    """Estimate noise std (DN) robustly from flat high-frequency CFA residuals (#4)."""
    if (mosaic.ndim != 2 or min(mosaic.shape) < 8 or not np.isfinite(mosaic).all()
            or not 0 < white <= 65535 or not 0 <= flat_percentile <= 100):
        raise ValueError("Expected 2D mosaic >= 8x8")
    residuals = []
    for ry in range(2):
        for rx in range(2):
            sub = mosaic[ry::2, rx::2].astype(np.float64)
            valid = sub < white
            if min(sub.shape) < 4 or valid.mean() < 0.2:
                continue
            lap = np.abs(
                sub[:-2, 1:-1] + sub[2:, 1:-1] + sub[1:-1, :-2] + sub[1:-1, 2:] - 4.0 * sub[1:-1, 1:-1]
            )
            inner_v = valid[1:-1, 1:-1] & valid[:-2, 1:-1] & valid[2:, 1:-1] & valid[1:-1, :-2] & valid[1:-1, 2:]
            vals = lap[inner_v]
            if vals.size < 16:
                continue
            # Trim top edge outliers while keeping the Gaussian noise core unbiased.
            cutoff = np.percentile(vals, flat_percentile)
            flat = vals[vals <= cutoff]
            if flat.size >= 8:
                # For 5-point Laplacian with Var(L)=20*sigma^2, MAD(L)=0.67449*sqrt(20)*sigma.
                sigma_est = float(np.median(vals)) / (0.67448975 * np.sqrt(20.0))
                if flat.size < vals.size:
                    sigma_est = float(np.median(flat)) / (0.60 * np.sqrt(20.0))
                residuals.append(sigma_est)
    if not residuals:
        raise ValueError("Insufficient flat pixels for noise estimation")
    return float(np.median(residuals))


def detect_hot_pixels(dark_frames, *, sigma_thresh=6.0):
    """Detect persistent hot pixels across >= 2 dark frames (#12)."""
    frames = [np.asarray(f, dtype=np.float64) for f in dark_frames]
    if len(frames) < 2:
        raise ValueError("Need >= 2 dark frames")
    shape = frames[0].shape
    if not np.isfinite(sigma_thresh) or sigma_thresh <= 0 or any(
            f.shape != shape or f.ndim != 2 or not np.isfinite(f).all() for f in frames):
        raise ValueError("Dark frames must share shape")
    med_frame = np.median(np.stack(frames, axis=0), axis=0)
    mask = np.zeros(shape, dtype=bool)
    for ry in range(2):
        for rx in range(2):
            sub = med_frame[ry::2, rx::2]
            center = float(np.median(sub))
            mad = float(np.median(np.abs(sub - center)))
            sigma = max(1.4826 * mad, 1.0)
            mask[ry::2, rx::2] = (sub - center) > (sigma_thresh * sigma)
    return mask


def winsorized_mean_stack(frames, *, trim_ratio=0.15, white=16383):
    """Bayer-safe Winsorized mean stack across N matched uint16 frames (#13)."""
    stack = np.stack([np.asarray(f, dtype=np.float64) for f in frames], axis=0)
    if (stack.shape[0] < 3 or not 0.0 <= trim_ratio < 0.49 or not 0 < white <= 65535
            or stack.ndim != 3 or not np.isfinite(stack).all() or stack.min() < 0 or stack.max() > 65535):
        raise ValueError("Need >= 3 frames and trim_ratio in [0, 0.49)")
    n = stack.shape[0]
    k = int(np.floor(n * trim_ratio))
    if k == 0:
        out = np.mean(stack, axis=0)
    else:
        ordered = np.sort(stack, axis=0)
        low = ordered[k:k + 1]
        high = ordered[n - 1 - k:n - k]
        clipped = np.clip(ordered, low, high)
        out = np.mean(clipped, axis=0)
    out = np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)
    # Preserve reference clipping at sites clipped in all frames without dragging down to white - 1
    all_clipped = np.all(stack >= white, axis=0)
    out[all_clipped] = np.asarray(frames[0], dtype=np.uint16)[all_clipped]
    return out


def estimate_posterior_variance(frames, *, white=16383, noise_dn=6.0):
    """Compute per-pixel uncertainty / posterior variance map from unclipped samples (#14, #15)."""
    stack = np.stack([np.asarray(f, dtype=np.float64) for f in frames], axis=0)
    if (stack.shape[0] < 2 or not 0 < noise_dn < white <= 65535
            or not np.isfinite(stack).all() or stack.ndim != 3):
        raise ValueError("Need >= 2 frames")
    valid = stack < white
    count = np.sum(valid, axis=0)
    masked = np.where(valid, stack, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_v = np.nanmean(masked, axis=0)
        sq = (masked - mean_v) ** 2
        emp_var = np.where(count >= 2, np.nansum(sq, axis=0) / np.maximum(count - 1, 1), noise_dn * noise_dn)
    return (emp_var / np.maximum(count, 1.0)).astype(np.float32)


def suppress_ca_fringing(rgb, *, strength=0.6, max_val=None):
    """Suppress purple lateral CA fringes on uint8, uint16, or float RGB (#8, #15)."""
    if (rgb.ndim != 3 or rgb.shape[-1] != 3 or not 0.0 <= strength <= 1.0
            or not np.isfinite(rgb).all() or (max_val is not None and not 0 < max_val <= 65535)):
        raise ValueError("Expected RGB image and strength in [0, 1]")
    out = rgb.astype(np.float32).copy()
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    if max_val is None:
        if rgb.dtype == np.uint16:
            max_val = 65535.0
        elif rgb.dtype == np.uint8:
            max_val = 255.0
        else:
            peak = float(np.nanmax(out)) if out.size else 1.0
            max_val = 1.0 if peak <= 1.5 else (16383.0 if peak <= 16383.0 else 65535.0)
    # Detect bright purple fringe (both R and B substantially above G)
    purple = np.maximum(np.minimum(r, b) - g, 0.0)
    thresh = 0.08 * max_val
    mask = purple > thresh
    if np.any(mask):
        shift = strength * (purple[mask] - thresh)
        out[..., 0][mask] = np.clip(r[mask] - shift, 0.0, max_val)
        out[..., 2][mask] = np.clip(b[mask] - shift, 0.0, max_val)
    if np.issubdtype(rgb.dtype, np.integer):
        bounds = np.iinfo(rgb.dtype)
        return np.rint(np.clip(out, bounds.min, bounds.max)).astype(rgb.dtype)
    return out.astype(rgb.dtype)
