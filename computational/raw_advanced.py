"""Advanced desktop computational RAW routines (Group A, items #1-#3, #11, #13-#15).

All functions are host-testable and non-destructive. No physical camera claims.
"""
import cv2
import numpy as np

from cfa_inverse import reconstruct


def pixel_aperture_psf(*, f_stop=5.6, pitch_um=5.97, wavelength_nm=550.0, size=5):
    """Build a normalized 2D PSF approximating Airy diffraction + square pixel aperture (#1)."""
    if f_stop <= 0.0 or pitch_um <= 0.0 or wavelength_nm <= 0.0 or size < 3 or size % 2 == 0:
        raise ValueError("Invalid optical PSF parameters")
    sigma_airy_um = 0.42 * (wavelength_nm * 1e-3) * f_stop
    sigma_px = np.sqrt((sigma_airy_um / pitch_um)**2 + (1.0 / 12.0))
    rad = size // 2
    y, x = np.mgrid[-rad:rad + 1, -rad:rad + 1].astype(np.float64)
    kernel = np.exp(-0.5 * (x * x + y * y) / max(sigma_px * sigma_px, 1e-6))
    return kernel / kernel.sum()


def reconstruct_irls(frames, shifts, *, white, noise_dn, outer_iters=2, inner_iters=12,
                     robust="huber", noise_model=None):
    """Multi-pass iteratively reweighted least squares wrapper around cfa_inverse.reconstruct (#2)."""
    if outer_iters < 1:
        raise ValueError("outer_iters must be >= 1")
    current = frames[0]
    result = current.astype(float)
    for _ in range(outer_iters):
        result = reconstruct(
            (current,) + tuple(frames[1:]), shifts,
            white=white, noise_dn=noise_dn, iterations=inner_iters,
            robust=robust, noise_model=noise_model,
        )
        current = np.rint(np.clip(result, 0.0, white - 1.0)).astype(np.uint16)
    return result


def tv_denoise_cfa(mosaic, *, weight=4.0, iterations=12, white=16383):
    """Edge-preserving total-variation denoising applied independently per CFA phase (#3)."""
    if mosaic.ndim != 2 or weight < 0.0 or iterations < 1:
        raise ValueError("Invalid TV denoise parameters")
    out = mosaic.astype(np.float64).copy()
    tau = 0.125
    for ry in range(2):
        for rx in range(2):
            u = out[ry::2, rx::2].copy()
            f = u.copy()
            clipped = f >= white
            for _ in range(iterations):
                gy = np.zeros_like(u)
                gx = np.zeros_like(u)
                gy[:-1, :] = u[1:, :] - u[:-1, :]
                gx[:, :-1] = u[:, 1:] - u[:, :-1]
                mag = np.sqrt(gx * gx + gy * gy + 1e-6)
                nx, ny = gx / mag, gy / mag
                div = np.zeros_like(u)
                div[:, :-1] += nx[:, :-1]
                div[:, 1:] -= nx[:, :-1]
                div[:-1, :] += ny[:-1, :]
                div[1:, :] -= ny[:-1, :]
                u = u + tau * (f - u + weight * div)
                u[clipped] = f[clipped]
            out[ry::2, rx::2] = u
    return np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)


def temporal_ghost_mask(reference, aligned, *, noise_dn, sigma_thresh=3.5, min_area=12):
    """Detect moving-subject ghost regions using morphology + connected components (#11)."""
    if reference.shape != aligned.shape:
        raise ValueError("Shapes must match")
    diff = np.abs(reference.astype(np.float32) - aligned.astype(np.float32))
    raw = (diff > sigma_thresh * noise_dn).astype(np.uint8)
    kernel = np.ones((3, 3), np.uint8)
    closed = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, kernel)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(closed, connectivity=8)
    mask = np.zeros(reference.shape, dtype=bool)
    for label in range(1, num_labels):
        if stats[label, cv2.CC_STAT_AREA] >= min_area:
            mask |= (labels == label)
    return mask


def burst_superres_2x(frames, shifts, *, white=16383, noise_dn=6.0):
    """Experimental 2x Bayer-aware drizzle / weighted kernel splatting super-resolution (#13)."""
    frames, shifts = tuple(frames), tuple(shifts)
    if len(frames) < 2 or len(frames) != len(shifts):
        raise ValueError("Expected >= 2 matched frames and shifts")
    h, w = frames[0].shape
    out_h, out_w = h * 2, w * 2
    accum = np.zeros((out_h, out_w), dtype=np.float64)
    weights = np.zeros((out_h, out_w), dtype=np.float64)

    for frame, (dy, dx) in zip(frames, shifts):
        f = frame.astype(np.float64)
        valid = f < white
        sy = int(np.rint(dy * 2.0))
        sx = int(np.rint(dx * 2.0))
        yy, xx = np.indices((h, w))
        ty = 2 * yy - sy
        tx = 2 * xx - sx
        inb = valid & (ty >= 0) & (ty < out_h) & (tx >= 0) & (tx < out_w)
        np.add.at(accum, (ty[inb], tx[inb]), f[inb])
        np.add.at(weights, (ty[inb], tx[inb]), 1.0)

    ref_up = np.repeat(np.repeat(frames[0].astype(np.float64), 2, axis=0), 2, axis=1)
    has_data = weights > 0.0
    result = ref_up.copy()
    result[has_data] = accum[has_data] / weights[has_data]
    return np.rint(np.clip(result, 0.0, white - 1.0)).astype(np.uint16), weights


def merge_hdr_brackets(frames, exposure_ratios, *, white=16383, black_level=0.0):
    """Merge exposure-bracketed linear RAW frames with highlight-safe weighting (#14)."""
    frames = tuple(frames)
    ratios = tuple(float(r) for r in exposure_ratios)
    if len(frames) < 2 or len(frames) != len(ratios) or any(r <= 0.0 for r in ratios):
        raise ValueError("Expected matching frames and positive exposure ratios")
    num = np.zeros(frames[0].shape, dtype=np.float64)
    den = np.zeros(frames[0].shape, dtype=np.float64)
    for frame, ratio in zip(frames, ratios):
        lin = np.maximum(frame.astype(np.float64) - black_level, 0.0)
        hi = white - black_level
        norm = lin / max(hi, 1.0)
        # Hat-shaped exposure weight down-weights deep shadows and near-clipping highlights
        w = np.where(frame < white, np.maximum(0.05, 1.0 - np.abs(2.0 * norm - 1.0)), 0.0) * (ratio * ratio)
        num += w * (lin / ratio)
        den += w
    merged = np.where(den > 0.0, num / np.maximum(den, 1e-12), frames[0].astype(np.float64) - black_level)
    return np.rint(np.clip(merged + black_level, 0.0, white - 1.0)).astype(np.uint16)


def quality_metrics_summary(estimate, truth, *, white=16383, edges=None):
    """Unified RMS, PSNR, normalized MAE, and per-phase error report (#15)."""
    est = estimate.astype(np.float64)
    ref = truth.astype(np.float64)
    if (est.shape != ref.shape or est.ndim != 2 or min(est.shape) < 4
            or not np.isfinite(est).all() or not np.isfinite(ref).all()
            or not np.isfinite(white) or not 0 < white <= 65535):
        raise ValueError("Expected matched finite CFA measurements")
    err = est - ref
    mse = float(np.mean(err * err))
    rms = float(np.sqrt(mse))
    psnr = float(10.0 * np.log10((white * white) / max(mse, 1e-12)))
    mae = float(np.mean(np.abs(err)))
    phase_rms = [
        float(np.sqrt(np.mean(err[y::2, x::2]**2)))
        for y in range(2) for x in range(2)
    ]
    # Global luminance structural similarity proxy
    mu_x, mu_y = float(est.mean()), float(ref.mean())
    var_x, var_y = float(est.var()), float(ref.var())
    cov = float(np.mean((est - mu_x) * (ref - mu_y)))
    c1, c2 = (0.01 * white)**2, (0.03 * white)**2
    ssim = ((2.0 * mu_x * mu_y + c1) * (2.0 * cov + c2)) / ((mu_x**2 + mu_y**2 + c1) * (var_x + var_y + c2))
    metrics = {
        "rms_dn": rms,
        "psnr_db": psnr,
        "mae_dn": mae,
        "ssim_global": float(ssim),
        "phase_rms_dn": phase_rms,
    }
    if edges is not None:
        from detail import slanted_edge_mtf
        # Same linear demosaic for both inputs and both measurements.
        demosaiced = [cv2.cvtColor(np.rint(np.clip(m,0,65535)).astype(np.uint16),
                                 cv2.COLOR_BayerRGGB2RGB).astype(np.float32)
                      for m in (est,ref)]
        luma = cv2.cvtColor(demosaiced[0],cv2.COLOR_RGB2GRAY)
        metrics["edges"] = slanted_edge_mtf(luma, edges)
        rgb_error = demosaiced[0]-demosaiced[1]
        chroma = rgb_error[..., [0,2]]-rgb_error[...,1,None]
        metrics["false_chroma_rms_dn"] = float(np.sqrt(np.mean(chroma**2)))
    return metrics
