"""Optional desktop linear RGB calibration; requires measured calibration inputs."""
import numpy as np

def calibrate(image, dark=None, flat=None, bad=None):
    a=np.asarray(image,dtype=np.float32).copy()
    if a.ndim!=3 or a.shape[-1]!=3 or not np.isfinite(a).all(): raise ValueError('Expected finite RGB')
    def frame(x):
        x=np.asarray(x,dtype=np.float32)
        if x.shape!=a.shape or not np.isfinite(x).all(): raise ValueError('Invalid calibration frame')
        return x
    if dark is not None: a-=frame(dark)
    if flat is not None:
        f=frame(flat)
        if np.any(f<=0): raise ValueError('Flat must be positive and dark-corrected')
        a*=np.median(f,axis=(0,1))/f
    if bad is not None:
        mask=np.asarray(bad,dtype=bool)
        if mask.shape!=a.shape[:2]: raise ValueError('Invalid bad pixel mask')
        original=a.copy()
        for y,x in np.argwhere(mask):
            ys=slice(max(0,y-1),y+2); xs=slice(max(0,x-1),x+2)
            neighbors=original[ys,xs][~mask[ys,xs]]
            if not len(neighbors): raise ValueError('No valid neighbors')
            a[y,x]=np.median(neighbors,axis=0)
    return a

def color_matrix(image,matrix):
    a=np.asarray(image,dtype=np.float32); m=np.asarray(matrix,dtype=np.float32)
    if a.ndim!=3 or a.shape[-1]!=3 or m.shape!=(3,3) or not np.isfinite(a).all() or not np.isfinite(m).all(): raise ValueError('Invalid color transform')
    return a@m.T


# Nominal starting parameters only — replace with measured dark-frame calibration
# from the target ILCE-7M2 firmware 4.01 sensor (#5).
ILCE7M2_NOISE_TABLE = {
    100: (2.8, 0.28),
    200: (3.2, 0.56),
    400: (4.1, 1.12),
    800: (5.6, 2.24),
    1600: (8.2, 4.48),
    3200: (13.0, 8.96),
    6400: (22.0, 17.92),
    12800: (39.0, 35.84),
    25600: (72.0, 71.68),
}


def noise_model_for_iso(iso):
    """Interpolate nominal (read_noise_dn, shot_gain) for a given ISO (#5)."""
    iso_f = float(iso)
    if not np.isfinite(iso_f) or iso_f <= 0.0:
        raise ValueError("ISO must be positive")
    keys = sorted(ILCE7M2_NOISE_TABLE.keys())
    if iso_f <= keys[0]:
        return ILCE7M2_NOISE_TABLE[keys[0]]
    if iso_f >= keys[-1]:
        return ILCE7M2_NOISE_TABLE[keys[-1]]
    log_keys = np.log2(np.asarray(keys, dtype=float))
    rn_vals = np.asarray([ILCE7M2_NOISE_TABLE[k][0] for k in keys], dtype=float)
    sg_vals = np.asarray([ILCE7M2_NOISE_TABLE[k][1] for k in keys], dtype=float)
    x = np.log2(iso_f)
    return (float(np.interp(x, log_keys, rn_vals)), float(np.interp(x, log_keys, sg_vals)))


def suppress_banding(mosaic, *, axis="rows", strength=1.0, white=16383):
    """Suppress row/column fixed-pattern banding on a uint16 Bayer mosaic (#6, #17)."""
    if mosaic.ndim != 2 or mosaic.dtype != np.uint16 or axis not in ("rows", "cols", "both") or not 0.0 <= strength <= 1.0:
        raise ValueError("Invalid banding suppression input")
    out = mosaic.astype(np.float64).copy()
    valid = out < white
    for ry in range(2):
        for rx in range(2):
            sub = out[ry::2, rx::2]
            v = valid[ry::2, rx::2]
            if not np.any(v):
                continue
            med = float(np.median(sub[v]))
            if axis in ("rows", "both"):
                for i in range(sub.shape[0]):
                    row_v = v[i]
                    if np.any(row_v):
                        sub[i] -= strength * (float(np.median(sub[i, row_v])) - med)
            if axis in ("cols", "both"):
                for j in range(sub.shape[1]):
                    col_v = v[:, j]
                    if np.any(col_v):
                        sub[:, j] -= strength * (float(np.median(sub[col_v, j])) - med)
            out[ry::2, rx::2] = sub
    res = np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)
    res[~valid] = mosaic[~valid]
    return res


def equalize_green_channels(mosaic, *, white=16383, max_ratio_adjust=0.10, origin=(0, 0)):
    """Equalize G1/G2 mean sensitivity ratio safely within +/- max_ratio_adjust (#7, #17)."""
    if mosaic.ndim != 2 or mosaic.dtype != np.uint16:
        raise ValueError("Expected uint16 2D Bayer mosaic")
    parity = (int(origin[0]) + int(origin[1])) % 2
    g1_slice = (slice(0, None, 2), slice(1 - parity, None, 2))
    g2_slice = (slice(1, None, 2), slice(parity, None, 2))
    out = mosaic.astype(np.float64).copy()
    g1 = out[g1_slice]
    g2 = out[g2_slice]
    h = min(g1.shape[0], g2.shape[0])
    w = min(g1.shape[1], g2.shape[1])
    v = (g1[:h, :w] < white) & (g2[:h, :w] < white)
    if not np.any(v):
        return mosaic.copy()
    m1 = float(np.median(g1[:h, :w][v]))
    m2 = float(np.median(g2[:h, :w][v]))
    if m1 <= 1.0 or m2 <= 1.0:
        return mosaic.copy()
    target = 0.5 * (m1 + m2)
    gain1 = float(np.clip(target / m1, 1.0 - max_ratio_adjust, 1.0 + max_ratio_adjust))
    gain2 = float(np.clip(target / m2, 1.0 - max_ratio_adjust, 1.0 + max_ratio_adjust))
    g1_mask = g1 < white
    g2_mask = g2 < white
    g1[g1_mask] *= gain1
    g2[g2_mask] *= gain2
    out[g1_slice] = g1
    out[g2_slice] = g2
    res = np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)
    sat = mosaic >= white
    res[sat] = mosaic[sat]
    return res


def apply_vignetting_correction(mosaic, flat_field, *, white=16383):
    """Apply flat-field lens shading correction in linear RAW space (#10, #16)."""
    if mosaic.shape != flat_field.shape or mosaic.ndim != 2:
        raise ValueError("Mosaic and flat_field must share 2D shape")
    f = np.asarray(flat_field, dtype=np.float64)
    if np.any(f <= 0.0) or not np.isfinite(f).all():
        raise ValueError("flat_field must be finite and positive")
    out = mosaic.astype(np.float64).copy()
    for ry in range(2):
        for rx in range(2):
            sub_f = f[ry::2, rx::2]
            gain = float(np.max(sub_f)) / sub_f
            sub = out[ry::2, rx::2]
            unclipped = sub < white
            sub[unclipped] *= gain[unclipped]
            out[ry::2, rx::2] = sub
    res = np.rint(np.clip(out, 0.0, white - 1.0)).astype(np.uint16)
    sat = mosaic >= white
    res[sat] = mosaic[sat]
    return res


def optical_black_pedestal(border, *, white=16383):
    """Median pedestal per row and column parity from a masked sensor strip."""
    a = np.asarray(border)
    if a.ndim != 2 or a.dtype != np.uint16 or a.shape[1] < 8 or not 0 < white <= 65535:
        raise ValueError("Expected a uint16 masked sensor strip with eight or more columns")
    rows = []
    for phase in (0, 1):
        active = a[:, phase::2].astype(float)
        valid = active < white
        if np.any(valid.sum(axis=1) < 3):
            raise ValueError("Insufficient unclipped optical-black samples")
        rows.append(np.nanmedian(np.where(valid, active, np.nan), axis=1))
    return np.column_stack(rows)
