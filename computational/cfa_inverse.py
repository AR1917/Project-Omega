"""Small desktop joint inverse experiment on the four reference CFA lattices."""
import cv2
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
    if kernel not in ("bilinear", "bicubic", "area"):
        raise ValueError(f"Unsupported interpolation kernel: {kernel}")
    shift = np.asarray(shift, dtype=float)
    y, x = np.indices(shape, dtype=float)
    y -= shift[0]
    x -= shift[1]

    is_integer = np.allclose(shift, np.round(shift), atol=1e-9)
    if is_integer and kernel != "area":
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
        # A Bayer phase has spacing two sensor pixels. Its pixel aperture is
        # half that spacing. Gauss integration evaluates the cubic over it.
        offsets = np.arange(-2, 4) if kernel == "area" else np.arange(-1, 3)
        valid = ((iy + offsets[0] >= 0) & (ix + offsets[0] >= 0)
                 & (iy + offsets[-1] < shape[0]) & (ix + offsets[-1] < shape[1]))
        fy, fx = (y - iy)[valid], (x - ix)[valid]
        if kernel == "area":
            nodes, coeff = np.polynomial.legendre.leggauss(8)
            def integrated(fraction):
                # Split at cubic knots so the quadrature is exact on each piece.
                center = fraction[None, :] - offsets[:, None]
                ends = (center-.25, np.clip(np.floor(center+.25), center-.25, center+.25),
                        center+.25)
                result = np.zeros_like(center)
                for lo, hi in zip(ends, ends[1:]):
                    for node, weight in zip(nodes, coeff):
                        result += weight*(hi-lo)*_catmull_rom(lo+(hi-lo)*(node+1)/2)
                return result
            wy, wx = integrated(fy), integrated(fx)
        else:
            wy = _catmull_rom(fy - offsets[:, None])
            wx = _catmull_rom(fx - offsets[:, None])
        # Keep the separable footprint in phase-lattice order.
        indices = np.stack([((iy[valid] + oy) * shape[1] + ix[valid] + ox)
                            for oy in offsets for ox in offsets])
        weights = (wy[:, None] * wx[None, :]).reshape(len(offsets)**2, len(fy)) if len(fy) else np.empty((len(offsets)**2, 0))

    def forward(plane):
        return np.einsum("ij,ij->j", weights, plane.ravel()[indices])

    def adjoint(samples):
        return np.bincount(indices.ravel(), (weights * samples).ravel(),
                           minlength=np.prod(shape)).reshape(shape)

    return forward, adjoint, valid, indices, is_integer and kernel != "area"


def observation(shape, shift, *, kernel="bicubic"):
    """Return forward and transpose for off-grid CFA sub-plane sampling.

    Shift maps reference coordinates to source coordinates, in plane pixels.
    Rows without a complete interpolation footprint are excluded.
    """
    forward, adjoint, valid, _, _ = _observation_with_footprint(shape, shift, kernel=kernel)
    return forward, adjoint, valid


def _pixel_noise(signal, noise_dn, noise_model):
    """Return per-sample noise std in DN (scalar or heteroscedastic Poisson-Gaussian)."""
    if noise_model is None:
        return noise_dn
    read_noise, shot_gain = noise_model
    return np.sqrt(np.maximum(read_noise**2 + shot_gain * np.maximum(signal, 0.0), 1e-6))


def _robust_weight(residual, sigma, robust):
    """Compute outlier weight from residual and local noise std."""
    if robust == "hard":
        return (np.abs(residual) <= 3.0 * sigma).astype(float)
    r = np.abs(residual) / np.maximum(sigma, 1e-9)
    if robust == "huber":
        k = 1.5
        return np.where(r <= k, 1.0, k / np.maximum(r, 1e-9)) * (r <= 4.0)
    if robust == "tukey":
        c = 3.5
        u = r / c
        return np.where(u < 1.0, (1.0 - u * u)**2, 0.0)
    raise ValueError(f"Unsupported robust weight mode: {robust}")


def _psf_blur_2d(plane, sigma):
    """Separable 3-tap Gaussian PSF approximation (no OpenCV dependency)."""
    if sigma <= 0.0:
        return plane
    rad = max(1, int(np.ceil(2.5 * sigma)))
    offsets = np.arange(-rad, rad + 1, dtype=float)
    kernel = np.exp(-0.5 * (offsets / sigma)**2)
    kernel /= kernel.sum()
    return cv2.sepFilter2D(plane, -1, kernel, kernel, borderType=cv2.BORDER_REFLECT)


def _phase_levels(value):
    levels = np.asarray(value, dtype=float)
    if levels.ndim == 0:
        return np.repeat(levels, 4)
    if levels.shape != (4,):
        raise ValueError("Expected scalar or four phase levels in array order")
    return levels


def _edge_laplacian(plane, movable, delta):
    vertical = 1 / np.hypot(1, np.diff(plane, axis=0)/delta)
    horizontal = 1 / np.hypot(1, np.diff(plane, axis=1)/delta)
    vertical *= movable[:-1] & movable[1:]
    horizontal *= movable[:, :-1] & movable[:, 1:]

    def apply(correction):
        result = np.zeros_like(correction)
        dy = vertical*np.diff(correction, axis=0)
        dx = horizontal*np.diff(correction, axis=1)
        result[:-1] -= dy
        result[1:] += dy
        result[:, :-1] -= dx
        result[:, 1:] += dx
        return result

    return apply


def reconstruct(frames, shifts, *, white, noise_dn, iterations=16, kernel="bicubic",
                robust="hard", noise_model=None, psf_sigma=0.0,
                cross_channel_weight=0.0, channel_shifts=None,
                defect_mask=None, black_level=0.0, highlight_knee=False,
                optical_psf=None, regularization=0.0, edge_scale_dn=24.0,
                return_diagnostics=False, _operator_cache=None):
    """Solve reference-anchored weighted least squares using conjugate gradients.

    Input mosaics share shape, origin, exposure and calibration. Conflicting
    samples and high-curvature neighborhoods (under fractional shifts) are gated
    before optimization to prevent interpolation-aliasing bias.
    Returns floating DN, retaining the original code at clipped reference sites
    unless ``highlight_knee=True`` propagates unclipped multi-frame evidence.
    """
    frames, shifts = tuple(frames), tuple(shifts)
    whites = _phase_levels(white)
    if (len(frames) < 2 or len(frames) != len(shifts) or tuple(shifts[0]) != (0, 0)
            or frames[0].ndim != 2 or min(frames[0].shape) < 4
            or any(a.shape != frames[0].shape or a.dtype != np.uint16 for a in frames)
            or not np.isfinite(shifts).all() or not np.isfinite(whites).all() or not 0 < noise_dn < whites.min()
            or whites.max() > 65535):
        raise ValueError("Invalid matched CFA observations or calibration")
    if not np.isfinite(psf_sigma) or psf_sigma < 0.0 or not (np.isfinite(cross_channel_weight) and 0.0 <= cross_channel_weight <= 1.0):
        raise ValueError("Invalid PSF or cross-channel coupling settings")
    if defect_mask is None:
        good_masks = [np.ones(frames[0].shape, dtype=bool) for _ in frames]
    elif isinstance(defect_mask, np.ndarray):
        if defect_mask.shape != frames[0].shape or defect_mask.dtype != bool:
            raise ValueError("defect_mask must be a boolean array matching frame shape")
        good_masks = [~defect_mask for _ in frames]
    else:
        d_list = tuple(defect_mask)
        if len(d_list) != len(frames) or any(m.shape != frames[0].shape or m.dtype != bool for m in d_list):
            raise ValueError("Per-frame defect_mask must match frames count and shape")
        good_masks = [~m for m in d_list]

    blacks = _phase_levels(black_level)
    if not np.isfinite(blacks).all() or np.any((blacks < 0) | (blacks >= whites)):
        raise ValueError("black_level values must be finite and in [0, white)")
    if not np.isfinite([regularization, edge_scale_dn]).all() or regularization < 0 or edge_scale_dn <= 0:
        raise ValueError("Invalid edge regularization")
    if optical_psf is not None:
        optical_psf = np.asarray(optical_psf, dtype=float)
        if (optical_psf.ndim != 2 or any(n % 2 != 1 or n > 31 for n in optical_psf.shape)
                or not np.isfinite(optical_psf).all() or optical_psf.min() < 0
                or optical_psf.sum() <= 0 or psf_sigma != 0):
            raise ValueError("Supply one finite, nonnegative, odd-sized optical PSF")
        optical_psf = optical_psf / optical_psf.sum()
    if isinstance(iterations, bool) or not isinstance(iterations, (int, np.integer)) or int(iterations) < 1:
        raise ValueError("iterations must be an integer >= 1")
    if channel_shifts is not None:
        try:
            cs_arr = np.asarray(channel_shifts, dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError("channel_shifts must be four finite (dy, dx) pairs") from exc
        if cs_arr.shape != (4, 2) or not np.isfinite(cs_arr).all():
            raise ValueError("channel_shifts must be four finite (dy, dx) pairs")
    if noise_model is not None:
        rn, sg = noise_model
        if not (np.isfinite(rn) and np.isfinite(sg) and rn >= 0.0 and sg >= 0.0):
            raise ValueError("noise_model must be (read_noise >= 0, shot_gain >= 0)")

    result = frames[0].astype(float)
    good_ref = good_masks[0]
    diagnostics = []

    # Reuse identical sampling operators across the four CFA phases when no
    # per-channel shifts split them. This is a pure memoization of the
    # deterministic operator build and preserves bit-identical output. A
    # caller-owned cache (used by reconstruct_tiled) additionally shares
    # operators across patches with identical shapes.
    if channel_shifts is None:
        operator_cache = _operator_cache if _operator_cache is not None else {}
    else:
        operator_cache = None

    def _operator(shape, eff_shift, kernel_name):
        if operator_cache is None:
            return _observation_with_footprint(shape, eff_shift, kernel=kernel_name)
        key = (shape, float(eff_shift[0]), float(eff_shift[1]), kernel_name)
        cached = operator_cache.get(key)
        if cached is None:
            cached = _observation_with_footprint(shape, eff_shift, kernel=kernel_name)
            operator_cache[key] = cached
        return cached

    # Precompute green-channel curvature proxy when cross-channel coupling is requested (#4)
    green_curv_map = None
    if cross_channel_weight > 0.0:
        g_proxy = 0.5 * (result[0::2, 1::2] + result[1::2, 0::2])
        d2y = np.zeros_like(g_proxy)
        d2x = np.zeros_like(g_proxy)
        d2y[1:-1, :] = np.abs(g_proxy[:-2, :] - 2.0 * g_proxy[1:-1, :] + g_proxy[2:, :])
        d2x[:, 1:-1] = np.abs(g_proxy[:, :-2] - 2.0 * g_proxy[:, 1:-1] + g_proxy[:, 2:])
        green_curv_map = np.maximum(d2y, d2x)

    for p_idx, (y, x) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        black = blacks[p_idx]
        plane = result[y::2, x::2] - black
        plane_good = good_ref[y::2, x::2]
        white_adj = whites[p_idx] - black
        movable = (plane < white_adj) & plane_good
        terms = []
        rhs = np.zeros_like(plane)
        per_ch_offset = (0.0, 0.0) if channel_shifts is None else tuple(channel_shifts[p_idx])

        for frame_idx, (frame, shift) in enumerate(zip(frames[1:], shifts[1:]), start=1):
            eff_shift = (np.asarray(shift, dtype=float) + np.asarray(per_ch_offset, dtype=float)) / 2.0
            fwd_raw, adj_raw, valid, indices, is_integer = _operator(
                plane.shape, eff_shift, kernel)
            if not np.any(valid):
                continue
            if optical_psf is not None:
                def forward(p, _f=fwd_raw):
                    return _f(cv2.filter2D(p, -1, optical_psf, borderType=cv2.BORDER_CONSTANT))

                def adjoint(s, _a=adj_raw):
                    return cv2.filter2D(_a(s), -1, optical_psf[::-1, ::-1],
                                        borderType=cv2.BORDER_CONSTANT)
            elif psf_sigma > 0.0:
                def forward(p, _f=fwd_raw, _s=psf_sigma):
                    return _f(_psf_blur_2d(p, _s))
                def adjoint(s, _a=adj_raw, _s=psf_sigma):
                    return _psf_blur_2d(_a(s), _s)
            else:
                forward, adjoint = fwd_raw, adj_raw

            src_plane = frame[y::2, x::2].astype(float) - black
            source = src_plane[valid]
            src_good = good_masks[frame_idx][y::2, x::2][valid]
            pred = forward(plane)
            residual = source - pred
            usable = movable
            if optical_psf is not None:
                footprint = optical_psf.shape
                usable = cv2.erode(movable.astype(np.uint8), np.ones(footprint, np.uint8),
                                   borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
            mov_ok = np.all(usable.ravel()[indices], axis=0)
            sigma = _pixel_noise(pred, noise_dn, noise_model)
            if is_integer:
                var_conf = 1.0
            elif kernel == "bicubic":
                vals = plane.ravel()[indices].reshape(4, 4, -1)
                d2y = np.abs(vals[0:2, 1:3] - 2.0 * vals[1:3, 1:3] + vals[2:4, 1:3]).max(axis=(0, 1))
                d2x = np.abs(vals[1:3, 0:2] - 2.0 * vals[1:3, 1:3] + vals[1:3, 2:4]).max(axis=(0, 1))
                curv = np.maximum(d2y, d2x)
                if green_curv_map is not None:
                    curv = (1.0 - cross_channel_weight) * curv + cross_channel_weight * np.maximum(
                        curv, green_curv_map[valid])
                var_conf = np.clip((10.0 * sigma - curv) / (4.0 * np.maximum(sigma, 1e-6)), 0.0, 1.0)
            else:
                vals = plane.ravel()[indices]
                span = vals.max(axis=0) - vals.min(axis=0)
                var_conf = np.clip((8.0 * sigma - span) / (4.0 * np.maximum(sigma, 1e-6)), 0.0, 1.0)

            rob_w = _robust_weight(residual, sigma, robust)
            weights = var_conf * rob_w * ((source < white_adj) & src_good & mov_ok)
            rhs += adjoint(weights * residual)
            terms.append((forward, adjoint, weights))

        if not terms:
            diagnostics.append(dict(phase=p_idx, iterations=0, residual_norm=0., converged=False,
                                    supported=False))
            continue
        penalty = _edge_laplacian(plane, movable, edge_scale_dn) if regularization else None
        correction = np.zeros_like(plane)
        residual = rhs.copy()
        direction = residual.copy()
        energy = np.sum(residual**2)
        steps = 0
        for _ in range(iterations):
            if energy < 1e-18:
                break
            applied = direction.copy()
            for forward, adjoint, weights in terms:
                applied += adjoint(weights * forward(direction))
            if penalty is not None:
                applied += regularization*penalty(direction)
            denom = np.sum(direction * applied)
            if denom <= 1e-18:
                break
            steps += 1
            step = energy / denom
            correction += step * direction
            residual -= step * applied
            next_energy = np.sum(residual**2)
            direction = residual + (next_energy / energy) * direction
            energy = next_energy
        diagnostics.append(dict(phase=p_idx, iterations=steps, residual_norm=float(np.sqrt(energy)),
                                converged=bool(energy < 1e-18), supported=bool(terms)))
        changed = movable & (correction != 0)
        updated = plane.copy()
        updated[changed] = np.clip(plane[changed] + correction[changed], 0.0, np.ceil(white_adj) - 1.0)

        # Optional highlight recovery: sample shifted unclipped, defect-free source pixels (#4)
        if highlight_knee:
            clipped = (plane >= white_adj) & plane_good
            if np.any(clipped):
                unclipped_neighbors = []
                for frame_idx, (frame, shift) in enumerate(zip(frames[1:], shifts[1:]), start=1):
                    eff_shift = (np.asarray(shift, dtype=float) + np.asarray(per_ch_offset, dtype=float)) / 2.0
                    fwd_h, _, valid_h, indices_h, _ = _operator(
                        plane.shape, -eff_shift, "bilinear")
                    if not np.any(valid_h):
                        continue
                    src_h = frame[y::2, x::2].astype(float) - black
                    src_ok = (src_h < white_adj) & good_masks[frame_idx][y::2, x::2]
                    foot_ok = np.all(src_ok.ravel()[indices_h], axis=0)
                    sampled_h = fwd_h(np.where(src_ok, src_h, 0.0))
                    vals_h = np.full(plane.shape, np.nan, dtype=float)
                    vals_h[valid_h] = np.where(foot_ok, sampled_h, np.nan)
                    unclipped_neighbors.append(vals_h)
                if unclipped_neighbors:
                    stack_h = np.stack(unclipped_neighbors, axis=0)
                    has_ok = clipped & np.any(np.isfinite(stack_h), axis=0)
                    if np.any(has_ok):
                        updated[has_ok] = np.clip(np.nanmedian(stack_h[:, has_ok], axis=0), 0.0, np.ceil(white_adj) - 1.0)

        result[y::2, x::2] = updated + black
    return (result, diagnostics) if return_diagnostics else result


def reconstruct_tiled(frames, shifts, *, white, noise_dn, iterations=16,
                      robust="hard", tile_size=512, tile_channel_shifts=None, **options):
    """Solve overlapping even-aligned patches. Independent CG steps can differ slightly."""
    frames, shifts = tuple(frames), tuple(shifts)
    if (not frames or len(frames) != len(shifts) or tile_size < 32 or tile_size % 2
            or any(f.shape != frames[0].shape for f in frames)
            or not np.isfinite(shifts).all() or np.max(np.abs(shifts)) > 64):
        raise ValueError("Invalid tile size, frames or shifts")
    if tile_channel_shifts is not None and "channel_shifts" in options:
        raise ValueError("Use a constant shift or a tile calibration callback")
    height, width = frames[0].shape
    diagnostics = []
    result = np.empty((height, width), dtype=np.float64)
    # Bicubic normal operator spreads by three same-color sites per iteration.
    margin = 2*int(np.ceil(np.max(np.abs(shifts))/2)) + 6*(iterations+1)
    psf = options.get("optical_psf")
    psf_radius = max(np.shape(psf))//2 if psf is not None else int(np.ceil(2.5*options.get("psf_sigma", 0)))
    margin += 8*(iterations+1) if options.get("kernel") == "area" else 0
    margin += 8*psf_radius*(iterations+1)
    shared_cache = {} if options.get("channel_shifts") is None and tile_channel_shifts is None else None
    for y in range(0, height, tile_size):
        for x in range(0, width, tile_size):
            top, left = max(0, y-margin), max(0, x-margin)
            bottom, right = min(height, y+tile_size), min(width, x+tile_size)
            patch = np.s_[top:bottom+margin, left:right+margin]
            local = dict(options)
            if tile_channel_shifts is not None:
                local["channel_shifts"] = tile_channel_shifts((y+bottom-1)/2, (x+right-1)/2)
                if np.max(np.abs(local["channel_shifts"])) > 16:
                    raise ValueError("Tile CA shifts exceed supported range")
            if local.get("channel_shifts") is not None and np.max(np.abs(local["channel_shifts"])) > 16:
                raise ValueError("CA shifts exceed supported range")
            if local.get("channel_shifts") is not None:
                patch = np.s_[max(0, top-16):bottom+margin+16, max(0, left-16):right+margin+16]
                top, left = patch[0].start, patch[1].start
            if local.get("defect_mask") is not None:
                mask = local["defect_mask"]
                local["defect_mask"] = mask[patch] if isinstance(mask, np.ndarray) else [m[patch] for m in mask]
            if shared_cache is not None and local.get("channel_shifts") is None:
                local["_operator_cache"] = shared_cache
            solved = reconstruct([f[patch] for f in frames], shifts, white=white,
                                 noise_dn=noise_dn, iterations=iterations, robust=robust, **local)
            if local.get("return_diagnostics"):
                solved, phases = solved
                diagnostics.append(dict(origin_yx=[y, x], phases=phases))
            result[y:bottom, x:right] = solved[y-top:bottom-top, x-left:right-left]
    return (result, diagnostics) if options.get("return_diagnostics") else result
