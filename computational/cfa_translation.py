"""Experimental desktop RAW fusion using a known reference-to-source translation."""
import numpy as np


def fuse(reference, source, shift, *, noise_dn, white, reference_origin=(0, 0),
         source_origin=(0, 0), return_diagnostics=False):
    """Fuse equal-exposure uint16 mosaics with identical sensor calibration.

    Origins and shift are (y, x) in sensor pixels. At a reference sensor
    coordinate p, sample the source at p + shift. Origins describe the first
    stored sample's position in the common sensor Bayer lattice.
    """
    if (reference.dtype != np.uint16 or source.dtype != np.uint16
            or reference.ndim != 2 or source.ndim != 2
            or min(*reference.shape, *source.shape) < 4):
        raise ValueError("Expected two uint16 Bayer mosaics")
    dy, dx = shift
    if not np.isfinite([dy, dx, noise_dn, white]).all() or not 0 < noise_dn < white <= 65535:
        raise ValueError("Invalid translation or calibration")
    if max(abs(dy), abs(dx)) > 64:
        raise ValueError("Translation outside supported range")
    if any(not isinstance(v, (int, np.integer)) for v in (*reference_origin, *source_origin)):
        raise ValueError("Origins must be integer sensor coordinates")
    output = reference.copy()
    support = np.zeros(reference.shape, bool)
    reasons = {name: np.zeros(reference.shape, bool) for name in
               ("border", "saturation", "photometric_disagreement", "interpolation_variation")} if return_diagnostics else None
    confidence = np.zeros(reference.shape, np.float32) if return_diagnostics else None
    for ry in range(2):
        for rx in range(2):
            sy = (ry + reference_origin[0] - source_origin[0]) % 2
            sx = (rx + reference_origin[1] - source_origin[1]) % 2
            plane = source[sy::2, sx::2]
            target = reference[ry::2, rx::2]
            for start in range(0, target.shape[0], 128):
                end = min(start + 128, target.shape[0])
                y = np.arange(start, end) + (ry + reference_origin[0] + dy - source_origin[0] - sy) / 2
                x = np.arange(target.shape[1]) + (rx + reference_origin[1] + dx - source_origin[1] - sx) / 2
                iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
                fy, fx = (y - iy)[:, None], (x - ix)[None, :]
                estimate = np.zeros((end-start, len(x)), np.float32)
                valid = np.ones(estimate.shape, bool)
                border = np.zeros(estimate.shape, bool) if return_diagnostics else None
                saturation = np.zeros(estimate.shape, bool) if return_diagnostics else None
                low = np.full(estimate.shape, 65535, np.uint16)
                high = np.zeros(estimate.shape, np.uint16)
                for a, wy in enumerate((1-fy, fy)):
                    for b, wx in enumerate((1-fx, fx)):
                        weight = wy * wx
                        yy, xx = iy+a, ix+b
                        inside = ((yy >= 0) & (yy < plane.shape[0]))[:, None] & ((xx >= 0) & (xx < plane.shape[1]))[None, :]
                        value = plane[np.ix_(yy.clip(0, plane.shape[0]-1), xx.clip(0, plane.shape[1]-1))]
                        used = weight > 0
                        valid &= ~used | (inside & (value < white))
                        if return_diagnostics:
                            border |= used & ~inside
                            saturation |= used & inside & (value >= white)
                        estimate += weight * value
                        np.minimum(low, value, out=low, where=used)
                        np.maximum(high, value, out=high, where=used)
                base = target[start:end]
                if return_diagnostics:
                    saturation |= base >= white
                    sl = np.s_[ry+2*start:ry+2*end:2, rx::2]
                    reasons["border"][sl] = border
                    reasons["saturation"][sl] = saturation
                    reasons["photometric_disagreement"][sl] = abs(estimate-base) > 3*noise_dn
                    reasons["interpolation_variation"][sl] = high.astype(np.int32)-low > 8*noise_dn
                valid &= (base < white) & (abs(estimate-base) <= 3*noise_dn)
                # Reject neighborhoods whose variation is too large to safely interpolate.
                valid &= high.astype(np.int32)-low <= 8*noise_dn
                out = output[ry+2*start:ry+2*end:2, rx::2]
                if return_diagnostics:
                    contrast = high.astype(np.int32)-low
                    score = (1-np.minimum(abs(estimate-base)/(3*noise_dn), 1)) * (
                        1-np.minimum(contrast/(8*noise_dn), 1))
                    confidence[sl] = np.where(valid, score, 0)
                out[valid] = np.rint((base[valid]+estimate[valid])/2).astype(np.uint16)
                support[ry+2*start:ry+2*end:2, rx::2] = valid
    if return_diagnostics:
        # Masks can overlap. Exclusive counts follow the order below and
        # partition all rejected pixels; the original decision is unchanged.
        remaining = ~support
        exclusive = {}
        for name, mask in reasons.items():
            exclusive[name] = int((remaining & mask).sum())
            remaining &= ~mask
        exclusive["other"] = int(remaining.sum())
        return output, support, {"reason_masks": reasons, "source_confidence": confidence,
                                 "reference_fallback": ~support,
                                 "exclusive_counts": exclusive,
                                 "overlapping_counts": {k: int(v.sum()) for k,v in reasons.items()}}
    return output, support
