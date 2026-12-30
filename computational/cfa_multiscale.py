"""Experimental equal-exposure, CFA-phase-safe low-band burst fusion."""
import cv2
import numpy as np


def adaptive_sigma_for_registration(base_sigma, *, noise_dn, uncertainty_px=0.0):
    """Scale low-band split sigma upward gently when registration uncertainty grows (#7)."""
    sigma = float(base_sigma) + 1.5 * max(0.0, float(uncertainty_px))
    if noise_dn > 16.0:
        sigma += 0.5
    return float(np.clip(sigma, 0.5, 8.0))


def fuse_low_band(reference, source, shift, *, noise_dn, white,
                  reference_origin=(0, 0), source_origin=(0, 0), sigma=2.0,
                  feather_sigma=0.0, defect_mask=None, directional_detail=0.0):
    """Average reliable low-frequency signal while retaining reference detail.

    Coordinates and CFA origin follow cfa_translation.fuse. The confidence map
    is a continuous source contribution weight, zero on unreliable pixels.
    This is an experimental desktop method; no camera calibration is implied.
    """
    if (reference.dtype != np.uint16 or source.dtype != np.uint16 or
            reference.ndim != 2 or source.ndim != 2 or
            min(*reference.shape, *source.shape) < 12):
        raise ValueError("Expected two uint16 Bayer mosaics")
    if not np.isfinite([*shift, noise_dn, white, sigma, feather_sigma]).all() or not (0 < noise_dn < white <= 65535 and 0.5 <= sigma <= 8 and 0.0 <= feather_sigma <= 6.0 and max(abs(v) for v in shift) <= 64):
        raise ValueError("Invalid translation or calibration")
    if any(not isinstance(v, (int, np.integer)) for v in (*reference_origin, *source_origin)):
        raise ValueError("Origins must be integer sensor coordinates")
    if defect_mask is not None and (defect_mask.shape != reference.shape or defect_mask.dtype != bool):
        raise ValueError("defect_mask must be boolean and match reference shape")
    if not np.isfinite(directional_detail) or not 0 <= directional_detail <= .5:
        raise ValueError("Directional detail must be between 0 and 0.5")
    output = reference.copy()
    confidence = np.zeros(reference.shape, np.float32)
    for ry in range(2):
        for rx in range(2):
            sy = (ry + reference_origin[0] - source_origin[0]) % 2
            sx = (rx + reference_origin[1] - source_origin[1]) % 2
            ref = reference[ry::2, rx::2].astype(np.float32)
            src = source[sy::2, sx::2].astype(np.float32)
            yy, xx = np.indices(ref.shape, dtype=np.float32)
            yy += (ry+reference_origin[0]+shift[0]-source_origin[0]-sy)/2
            xx += (rx+reference_origin[1]+shift[1]-source_origin[1]-sx)/2
            inside = (yy >= 0) & (xx >= 0) & (yy <= src.shape[0]-1) & (xx <= src.shape[1]-1)
            sampled = cv2.remap(src, xx, yy, cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            valid_src = cv2.remap((src < white).astype(np.float32), xx, yy,
                                  cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                  borderValue=0) > .999
            valid = inside & valid_src & (ref < white)
            if defect_mask is not None:
                valid &= ~defect_mask[ry::2, rx::2]
            kernel = (0, 0)
            # Blur both planes before comparing so differing subpixel samples
            # of fine detail cannot masquerade as low-frequency disagreement.
            ref_low = cv2.GaussianBlur(ref, kernel, sigma)
            src_low = cv2.GaussianBlur(sampled, kernel, sigma)
            safe = cv2.erode(valid.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
            delta = src_low-ref_low
            # Local, low-band agreement is measured against smoothed noise.
            # A hard guard remains for motion and exposure mismatch.
            agreement = np.clip((3*noise_dn-np.abs(delta))/(2*noise_dn), 0, 1)
            if feather_sigma > 0.0:
                # Feather motion boundaries while strictly preserving zero outside safe (#12)
                agreement = cv2.GaussianBlur(agreement.astype(np.float32), (0, 0), feather_sigma)
            weight = .5*agreement*safe
            fused = ref + weight*delta
            if directional_detail:
                gradients = [tuple(cv2.Sobel(image, cv2.CV_32F, dx, dy, ksize=3, scale=.125)
                                   for dx, dy in ((1,0),(0,1))) for image in (ref_low, src_low)]
                (gx, gy), (hx, hy) = gradients
                strength = np.hypot(gx, gy)
                consistency = (gx*hx+gy*hy)/np.maximum(strength*np.hypot(hx, hy), 1e-6)
                # Preserve the reference on weak, misoriented or aliased edges.
                detail_error = sampled-ref-delta
                direction = np.clip((consistency-.9)*10, 0, 1)*(strength>2*noise_dn)
                agreement_high = np.clip(1-np.abs(detail_error)/(2*noise_dn),0,1)
                fused += directional_detail*weight*direction*agreement_high*detail_error
            result = np.rint(np.clip(fused, 0, white - 1)).astype(np.uint16)
            unchanged = weight <= 0
            result[unchanged] = reference[ry::2, rx::2][unchanged]
            output[ry::2, rx::2] = result
            confidence[ry::2, rx::2] = weight
    return output, confidence


def fuse_low_band_burst(frames, shifts, *, noise_dn, white, sigma=2.0,
                        feather_sigma=1.0, uncertainty_px=0.0):
    """Robust N-frame (>2) low-band burst fusion anchored on frames[0] (#6).

    Combines matching-phase low-band residuals from every frame using agreement
    weights and returns (fused_uint16, mean_source_weight_float32).
    """
    frames, shifts = tuple(frames), tuple(shifts)
    if len(frames) < 2 or len(frames) != len(shifts) or tuple(shifts[0]) != (0, 0):
        raise ValueError("Expected >=2 matched frames with reference shift (0, 0)")
    ref = frames[0]
    eff_sigma = adaptive_sigma_for_registration(sigma, noise_dn=noise_dn, uncertainty_px=uncertainty_px)
    ref_f = ref.astype(np.float32)
    weighted_delta = np.zeros_like(ref_f)
    total_w = np.zeros_like(ref_f)
    for src, shift in zip(frames[1:], shifts[1:]):
        fused_i, weight_i = fuse_low_band(
            ref, src, shift, noise_dn=noise_dn, white=white,
            sigma=eff_sigma, feather_sigma=feather_sigma)
        # Recover exact per-frame low-band delta contribution
        w_src = np.clip(weight_i * 2.0, 0.0, 1.0)
        weighted_delta += (fused_i.astype(np.float32) - ref_f) * 2.0
        total_w += w_src
    # Normalized reference-anchored update: 1/(1 + sum(w_i)) * sum(w_i * delta_i)
    denom = 1.0 + total_w
    out = np.rint(np.clip(ref_f + weighted_delta / denom, 0.0, white - 1.0)).astype(np.uint16)
    unchanged = (total_w <= 0.0) | (ref >= white)
    out[unchanged] = ref[unchanged]
    mean_contrib = (total_w / denom).astype(np.float32)
    return out, mean_contrib
