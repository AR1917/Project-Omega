"""Conservative desktop translation estimation for calibrated RGGB mosaics."""
from dataclasses import dataclass

import cv2
import numpy as np

from cfa_translation import fuse


@dataclass(frozen=True)
class Registration:
    shift: tuple[float, float]
    uncertainty_px: float
    confidence: float
    overlap: tuple[int, int, int, int]


def _green(raw, start, shape, origin, white):
    y, x = start
    h, w = shape
    patch = raw[y:y+h, x:x+w]
    parity = (y+x+sum(origin)) % 2
    a = patch[::2, 1-parity::2]
    b = patch[1::2, parity::2]
    valid = (a < white) & (b < white)
    if valid.mean() < .9:
        return None
    proxy = (a.astype(np.float32)+b)*.5
    proxy[~valid] = np.median(proxy[valid])
    proxy = cv2.GaussianBlur(proxy, (0, 0), .8)
    return proxy - cv2.GaussianBlur(proxy, (0, 0), 4)


def estimate_translation(reference, source, *, white, reference_origin=(0, 0),
                         source_origin=(0, 0), max_shift=16, noise_dn=4):
    """Return reference-to-source (dy, dx), tile scatter and overlap, or None.

    Origins are integer sensor coordinates. Overlap is a half-open rectangle
    in reference array coordinates. Confidence is a screening score, and
    uncertainty is empirical tile disagreement rather than a confidence bound.
    """
    if any(a.dtype != np.uint16 or a.ndim != 2 for a in (reference, source)):
        raise ValueError("Expected uint16 Bayer mosaics")
    if not np.isfinite([white, noise_dn, max_shift]).all() or not 0 < noise_dn < white <= 65535 or not 0 < max_shift <= 64:
        raise ValueError("Invalid registration settings")
    if any(not isinstance(v, (int, np.integer)) for v in (*reference_origin, *source_origin)):
        raise ValueError("Origins must be integer sensor coordinates")
    lo = tuple(max(a, b) for a, b in zip(reference_origin, source_origin))
    hi = tuple(min(a+n, b+m) for a, b, n, m in zip(reference_origin, source_origin, reference.shape, source.shape))
    side = min(384, min(b-a for a, b in zip(lo, hi)) // 2) & ~1
    if side < 48:
        return None
    margin = int(np.ceil(max_shift / 2)) + 2
    observations = []
    for y in np.linspace(lo[0], hi[0]-side, 3, dtype=int):
        for x in np.linspace(lo[1], hi[1]-side, 3, dtype=int):
            a = _green(reference, (y-reference_origin[0], x-reference_origin[1]), (side, side), reference_origin, white)
            b = _green(source, (y-source_origin[0], x-source_origin[1]), (side, side), source_origin, white)
            if a is None or b is None or min(a.std(), b.std()) < max(2, noise_dn):
                continue
            template = a[margin:-margin, margin:-margin]
            if min(template.shape) < 12 or template.std() < noise_dn:
                continue
            scores = cv2.matchTemplate(b, template, cv2.TM_CCOEFF_NORMED)
            _, score, _, (ix, iy) = cv2.minMaxLoc(scores)
            if score < .85 or not (0 < iy < len(scores)-1 and 0 < ix < scores.shape[1]-1):
                continue
            competitors = scores.copy()
            competitors[max(iy-3, 0):iy+4, max(ix-3, 0):ix+4] = -1
            if score - competitors.max() < .001:
                continue
            patch = scores[iy-1:iy+2, ix-1:ix+2].astype(float)
            gradient = np.array([patch[2,1]-patch[0,1], patch[1,2]-patch[1,0]])/2
            cross = (patch[2,2]-patch[0,2]-patch[2,0]+patch[0,0])/4
            hessian = np.array([[patch[2,1]+patch[0,1]-2*score, cross],
                                [cross, patch[1,2]+patch[1,0]-2*score]])
            if np.linalg.eigvalsh(hessian)[-1] >= -1e-5:
                continue
            offset = -np.linalg.solve(hessian, gradient)
            if max(abs(offset)) > 1:
                continue
            shift = 2*(np.array([iy, ix])+offset-margin)
            if max(abs(shift)) <= max_shift:
                observations.append((shift, score))
    if len(observations) < 6:
        return None
    shifts = np.array([p for p, _ in observations])
    center = np.median(shifts, axis=0)
    agree = np.linalg.norm(shifts-center, axis=1) <= .35
    if agree.sum() < 6:
        return None
    dy, dx = np.median(shifts[agree], axis=0).tolist()
    uncertainty = float(np.max(np.linalg.norm(shifts[agree]-[dy, dx], axis=1)))
    confidence = float(np.median(np.array([s for _, s in observations])[agree])*agree.sum()/9)
    top, left = [max(0, int(np.ceil(b-a-d))) for a,b,d in zip(reference_origin,source_origin,(dy,dx))]
    bottom, right = [min(n, int(np.floor(b+m-1-a-d))+1) for a,b,d,n,m in zip(reference_origin,source_origin,(dy,dx),reference.shape,source.shape)]
    if bottom <= top or right <= left:
        return None
    return Registration((dy, dx), uncertainty, confidence, (top,left,bottom,right))


def fuse_automatic(reference, source, *, noise_dn, white, reference_origin=(0, 0),
                   source_origin=(0, 0)):
    """Automatically register and fuse equal-exposure RGGB; preserve reference on failure."""
    options = dict(noise_dn=noise_dn, white=white, reference_origin=reference_origin, source_origin=source_origin)
    registration = estimate_translation(reference, source, **options)
    if registration is None:
        return reference.copy(), np.zeros(reference.shape, bool), None
    output, mask = fuse(reference, source, registration.shift, **options)
    return output, mask, registration
