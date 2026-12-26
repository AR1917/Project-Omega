"""Small desktop joint inverse experiment on the four reference CFA lattices."""
import numpy as np


def observation(shape, shift):
    """Return forward and transpose for bilinear off-grid sampling.

    Shift maps reference coordinates to source coordinates, in plane pixels.
    Rows without a complete interpolation footprint are excluded.
    """
    y, x = np.indices(shape, dtype=float)
    y -= shift[0]
    x -= shift[1]
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    valid = (iy >= 0) & (ix >= 0) & (iy+1 < shape[0]) & (ix+1 < shape[1])
    fy, fx = (y-iy)[valid], (x-ix)[valid]
    indices = np.stack([((iy[valid]+a)*shape[1]+ix[valid]+b)
                        for a in range(2) for b in range(2)])
    weights = np.stack([(fy if a else 1-fy)*(fx if b else 1-fx)
                        for a in range(2) for b in range(2)])

    def forward(plane):
        return (weights*plane.ravel()[indices]).sum(axis=0)

    def adjoint(samples):
        return np.bincount(indices.ravel(), (weights*samples).ravel(),
                           minlength=np.prod(shape)).reshape(shape)

    return forward, adjoint, valid


def reconstruct(frames, shifts, *, white, noise_dn, iterations=16):
    """Solve reference-anchored weighted least squares using conjugate gradients.

    Input mosaics share shape, origin, exposure and calibration. Conflicting
    samples are screened against the reference prediction before optimization.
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
                forward, adjoint, valid = observation(plane.shape, np.asarray(shift)/2)
                source = frame[y::2, x::2][valid]
                residual = source-forward(plane)
                weights = ((source < white) & (forward(movable) >= 1-1e-12)
                           & (np.abs(residual) <= 3*noise_dn))
                rhs += adjoint(weights*residual)
                terms.append((forward, adjoint, weights))

            correction = np.zeros_like(plane)
            residual = rhs.copy()
            direction = residual.copy()
            energy = np.sum(residual**2)
            for _ in range(iterations):
                if energy < 1e-18:
                    break
                applied = direction.copy()
                for forward, adjoint, weights in terms:
                    applied += adjoint(weights*forward(direction))
                step = energy/np.sum(direction*applied)
                correction += step*direction
                residual -= step*applied
                next_energy = np.sum(residual**2)
                direction = residual + (next_energy/energy)*direction
                energy = next_energy
            changed = movable & (correction != 0)
            plane[changed] = np.clip(plane[changed]+correction[changed], 0, np.ceil(white)-1)
    return result
