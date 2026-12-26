"""Experimental equal-exposure, CFA-phase-safe low-band burst fusion."""
import cv2
import numpy as np


def fuse_low_band(reference, source, shift, *, noise_dn, white,
                  reference_origin=(0, 0), source_origin=(0, 0), sigma=2.0):
    """Average reliable low-frequency signal while retaining reference detail.

    Coordinates and CFA origin follow cfa_translation.fuse. The confidence map
    is a continuous source contribution weight, zero on unreliable pixels.
    This is an experimental desktop method; no camera calibration is implied.
    """
    if (reference.dtype != np.uint16 or source.dtype != np.uint16 or
            reference.ndim != 2 or source.ndim != 2 or
            min(*reference.shape, *source.shape) < 12):
        raise ValueError("Expected two uint16 Bayer mosaics")
    if not np.isfinite([*shift, noise_dn, white, sigma]).all() or not (0 < noise_dn < white <= 65535 and 0.5 <= sigma <= 8 and max(abs(v) for v in shift) <= 64):
        raise ValueError("Invalid translation or calibration")
    if any(not isinstance(v, (int, np.integer)) for v in (*reference_origin, *source_origin)):
        raise ValueError("Origins must be integer sensor coordinates")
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
            weight = .5*agreement*safe
            fused = ref + weight*delta
            output[ry::2, rx::2] = np.rint(np.clip(fused, 0, white-1)).astype(np.uint16)
            confidence[ry::2, rx::2] = weight
    return output, confidence
