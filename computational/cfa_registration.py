"""Conservative desktop translation estimation for calibrated RGGB mosaics."""
from dataclasses import dataclass

import cv2
import numpy as np

if __package__:
    from .cfa_translation import fuse
else:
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


def _full_green_bandpass(raw, origin, white):
    """Build a phase-safe green sublattice bandpass image preserving sensor parity (#6)."""
    h, w = (raw.shape[0] & ~1), (raw.shape[1] & ~1)
    patch = raw[:h, :w]
    parity = sum(origin) % 2
    g = patch[::2, 1 - parity::2].astype(np.float32)
    valid = g < white
    if np.any(valid) and not np.all(valid):
        g[~valid] = float(np.median(g[valid]))
    return cv2.GaussianBlur(g, (0, 0), 0.8) - cv2.GaussianBlur(g, (0, 0), 4.0)


def estimate_translation_pyramid(reference, source, *, white, reference_origin=(0, 0),
                                 source_origin=(0, 0), max_shift=64, levels=3, noise_dn=4):
    """Coarse-to-fine pyramid translation estimator on green proxy planes (#13/#14).

    Supports large shifts (including odd-pixel and subpixel offsets) via phase
    correlation on progressively refined levels. Returns (dy, dx) in sensor pixels.
    """
    if any(a.dtype != np.uint16 or a.ndim != 2 for a in (reference, source)):
        raise ValueError("Expected uint16 Bayer mosaics")
    if (not np.isfinite(noise_dn) or noise_dn <= 0
            or not np.isfinite(max_shift) or max_shift < 0
            or not np.isfinite(white) or white <= 0
            or isinstance(levels, bool) or not isinstance(levels, (int, np.integer)) or int(levels) < 1):
        raise ValueError("Invalid registration parameters: require finite positive noise_dn/white, max_shift >= 0, levels >= 1")
    ref_g = _full_green_bandpass(reference, reference_origin, white)
    src_g = _full_green_bandpass(source, source_origin, white)
    if min(*ref_g.shape, *src_g.shape) < 32:
        return None
    shift_half = np.array([0.0, 0.0], dtype=np.float64)
    for lvl in range(int(levels) - 1, -1, -1):
        scale = 1.0 / (2 ** lvl)
        r_lvl = cv2.resize(ref_g, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if lvl else ref_g
        s_lvl = cv2.resize(src_g, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if lvl else src_g
        if min(*r_lvl.shape, *s_lvl.shape) < 16:
            continue
        m = np.float32([[1.0, 0.0, -shift_half[1] * scale], [0.0, 1.0, -shift_half[0] * scale]])
        s_warped = cv2.warpAffine(s_lvl, m, (r_lvl.shape[1], r_lvl.shape[0]), flags=cv2.INTER_LINEAR)
        win = cv2.createHanningWindow((r_lvl.shape[1], r_lvl.shape[0]), cv2.CV_32F)
        (dx_p, dy_p), response = cv2.phaseCorrelate(r_lvl * win, s_warped * win)
        if not np.isfinite(response) or response < 0.05 or not np.isfinite([dx_p, dy_p]).all():
            return None
        shift_half += np.array([dy_p, dx_p], dtype=np.float64) / scale
    dy, dx = float(shift_half[0] * 2.0), float(shift_half[1] * 2.0)
    if not np.isfinite([dy, dx]).all() or max(abs(dy), abs(dx)) > max_shift:
        return None
    return (dy, dx)


def estimate_similarity_cfa(reference, source, *, white, reference_origin=(0, 0), source_origin=(0, 0)):
    """Estimate rotation, scale, and translation directly on CFA green proxies (#15)."""
    from handheld_overlay import estimate_similarity

    ref_g = _full_green_bandpass(reference, reference_origin, white)
    src_g = _full_green_bandpass(source, source_origin, white)
    def _to_u8(arr):
        lo, hi = np.percentile(arr, [2, 98])
        if hi <= lo:
            return np.zeros(arr.shape, dtype=np.uint8)
        return np.clip((arr - lo) * (255.0 / (hi - lo)), 0, 255).astype(np.uint8)
    mat = estimate_similarity(_to_u8(ref_g), _to_u8(src_g))
    # Map green-proxy (half-res) translation back to full sensor coordinates
    mat = mat.astype(np.float64).copy()
    mat[:, 2] *= 2.0
    return mat


def local_shift_field(reference, source, *, white, noise_dn=6, tile_size=384, max_shift=16):
    """Measure reference-to-source translations and independent LK agreement by tile."""
    if (reference.shape != source.shape or reference.ndim != 2
            or not isinstance(tile_size, int) or tile_size < 128 or tile_size % 2):
        raise ValueError("Expected matching mosaics and an even tile size of at least 128")
    h, w = reference.shape
    tiles = []
    for y in range(0, h, tile_size):
        for x in range(0, w, tile_size):
            a, b = reference[y:y+tile_size, x:x+tile_size], source[y:y+tile_size, x:x+tile_size]
            entry = dict(origin_yx=[y, x], shape=list(a.shape), shift_yx=None, lk_deviation_px=None)
            reg = estimate_translation(a, b, white=white, noise_dn=noise_dn, max_shift=max_shift)
            if reg is not None:
                pa, pb = [_full_green_bandpass(i, (0, 0), white) for i in (a, b)]
                scale = max(np.max(np.abs(pa)), np.max(np.abs(pb)), 1)
                a8, b8 = [np.clip(128+v*127/scale, 0, 255).astype(np.uint8) for v in (pa, pb)]
                points = cv2.goodFeaturesToTrack(a8, 80, .03, 6)
                if points is not None and len(points) >= 6:
                    initial = points + np.array(reg.shift[::-1], np.float32)/2
                    found, ok, _ = cv2.calcOpticalFlowPyrLK(a8, b8, points, initial, flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
                    if found is not None:
                        good = ok.ravel() != 0
                        if good.sum() >= 6:
                            shift = 2*np.median((found-points)[good,0], axis=0)[::-1]
                            entry["lk_deviation_px"] = float(np.linalg.norm(shift-reg.shift))
                entry.update(shift_yx=list(reg.shift), score=reg.confidence,
                             uncertainty_px=reg.uncertainty_px)
            tiles.append(entry)
    return tiles
