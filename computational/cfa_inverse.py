"""Small desktop joint inverse experiment on the four reference CFA lattices."""
import numpy as np


def _catmull_rom(t):
    """Evaluate Keys/Catmull-Rom cubic interpolation kernel (a = -0.5)."""
    a = -0.5
    at = np.abs(t)
    weights = np.zeros_like(at)
    inner = at < 1.0
    outer = (at >= 1.0) & (at < 2.0)
    weights[inner] = (a + 2.0) * at[inner]**3 - (a + 3.0) * at[inner]**2 + 1.0
    weights[outer] = a * at[outer]**3 - 5.0 * a * at[outer]**2 + 8.0 * a * at[outer] - 4.0 * a
    return weights


def _observation_with_footprint(shape, shift, *, kernel="bicubic"):
    """Build forward/adjoint operators plus sampling footprint metadata."""
    if kernel not in ("bilinear", "bicubic"):
        raise ValueError(f"Unsupported interpolation kernel: {kernel}")
    shift = np.asarray(shift, dtype=float)
    y, x = np.indices(shape, dtype=float)
    y -= shift[0]
    x -= shift[1]

    is_integer = np.allclose(shift, np.round(shift), atol=1e-9)
    if is_integer:
        iy = np.round(y).astype(int)
        ix = np.round(x).astype(int)
        valid = (iy >= 0) & (ix >= 0) & (iy < shape[0]) & (ix < shape[1])
        indices = (iy[valid] * shape[1] + ix[valid])[None, :]
        weights = np.ones((1, int(valid.sum())), dtype=float)
    elif kernel == "bilinear":
        iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
        valid = (iy >= 0) & (ix >= 0) & (iy + 1 < shape[0]) & (ix + 1 < shape[1])
        fy, fx = (y - iy)[valid], (x - ix)[valid]
        indices = np.stack([((iy[valid] + a) * shape[1] + ix[valid] + b)
                            for a in range(2) for b in range(2)])
        weights = np.stack([(fy if a else 1 - fy) * (fx if b else 1 - fx)
                            for a in range(2) for b in range(2)])
    else:
        iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
        valid = (iy >= 1) & (ix >= 1) & (iy + 2 < shape[0]) & (ix + 2 < shape[1])
        fy, fx = (y - iy)[valid], (x - ix)[valid]
        offsets = (-1, 0, 1, 2)
        wy = [_catmull_rom(fy - o) for o in offsets]
        wx = [_catmull_rom(fx - o) for o in offsets]
        indices = np.stack([((iy[valid] + oy) * shape[1] + ix[valid] + ox)
                            for oy in offsets for ox in offsets])
        weights = np.stack([wy_i * wx_j for wy_i in wy for wx_j in wx])

    def forward(plane):
        return (weights * plane.ravel()[indices]).sum(axis=0)

    def adjoint(samples):
        return np.bincount(indices.ravel(), (weights * samples).ravel(),
                           minlength=np.prod(shape)).reshape(shape)

    return forward, adjoint, valid, indices, is_integer


def observation(shape, shift, *, kernel="bicubic"):
    """Return forward and transpose for off-grid CFA sub-plane sampling.

    Shift maps reference coordinates to source coordinates, in plane pixels.
    Rows without a complete interpolation footprint are excluded.
    """
    forward, adjoint, valid, _, _ = _observation_with_footprint(shape, shift, kernel=kernel)
    return forward, adjoint, valid


def reconstruct(frames, shifts, *, white, noise_dn, iterations=16, kernel="bicubic"):
    """Solve reference-anchored weighted least squares using conjugate gradients.

    Input mosaics share shape, origin, exposure and calibration. Conflicting
    samples and high-curvature neighborhoods (under fractional shifts) are gated
    before optimization to prevent interpolation-aliasing bias.
    Returns floating DN, retaining the original code at clipped reference sites.
    """
    frames, shifts = tuple(frames), tuple(shifts)
    if (len(frames) < 2 or len(frames) != len(shifts) or tuple(shifts[0]) != (0, 0)
            or frames[0].ndim != 2 or min(frames[0].shape) < 4
            or any(a.shape != frames[0].shape or a.dtype != np.uint16 for a in frames)
            or not np.isfinite(shifts).all() or not 0 < noise_dn < white <= 65535):
        raise ValueError("Invalid matched CFA observations or calibration")
    result = frames[0].astype(float)
    for y in range(2):
        for x in range(2):
            plane = result[y::2, x::2]
            movable = plane < white
            terms = []
            rhs = np.zeros_like(plane)
            for frame, shift in zip(frames[1:], shifts[1:]):
                forward, adjoint, valid, indices, is_integer = _observation_with_footprint(
                    plane.shape, np.asarray(shift) / 2.0, kernel=kernel)
                if not np.any(valid):
                    continue
                source = frame[y::2, x::2][valid]
                residual = source - forward(plane)
                mov_ok = np.all(movable.ravel()[indices], axis=0)
                if is_integer:
                    var_conf = 1.0
                elif kernel == "bicubic":
                    vals = plane.ravel()[indices].reshape(4, 4, -1)
                    d2y = np.abs(vals[0:2, 1:3] - 2.0 * vals[1:3, 1:3] + vals[2:4, 1:3]).max(axis=(0, 1))
                    d2x = np.abs(vals[1:3, 0:2] - 2.0 * vals[1:3, 1:3] + vals[1:3, 2:4]).max(axis=(0, 1))
                    curv = np.maximum(d2y, d2x)
                    var_conf = np.clip((10.0 * noise_dn - curv) / (4.0 * noise_dn), 0.0, 1.0)
                else:
                    vals = plane.ravel()[indices]
                    span = vals.max(axis=0) - vals.min(axis=0)
                    var_conf = np.clip((8.0 * noise_dn - span) / (4.0 * noise_dn), 0.0, 1.0)
                weights = var_conf * ((source < white) & mov_ok & (np.abs(residual) <= 3 * noise_dn))
                rhs += adjoint(weights * residual)
                terms.append((forward, adjoint, weights))

            if not terms:
                continue
            correction = np.zeros_like(plane)
            residual = rhs.copy()
            direction = residual.copy()
            energy = np.sum(residual**2)
            for _ in range(iterations):
                if energy < 1e-18:
                    break
                applied = direction.copy()
                for forward, adjoint, weights in terms:
                    applied += adjoint(weights * forward(direction))
                denom = np.sum(direction * applied)
                if denom <= 1e-18:
                    break
                step = energy / denom
                correction += step * direction
                residual -= step * applied
                next_energy = np.sum(residual**2)
                direction = residual + (next_energy / energy) * direction
                energy = next_energy
            changed = movable & (correction != 0)
            plane[changed] = np.clip(plane[changed] + correction[changed], 0, np.ceil(white) - 1)
    return result
