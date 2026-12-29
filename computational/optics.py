"""Offline linear RGB tools. Calibration parameters must be measured, not guessed."""
import numpy as np
import cv2

def noise_variance(signal, shot, read):
    a=np.asarray(signal,dtype=float)
    if not np.isfinite(a).all() or not np.isfinite([shot,read]).all() or shot<0 or read<=0: raise ValueError('Invalid noise calibration')
    return shot*np.maximum(a,0)+read**2

def hdr(frames, exposure, shot, read):
    x=np.asarray(frames,dtype=float); t=np.asarray(exposure,dtype=float)
    if x.ndim!=4 or x.shape[-1]!=3 or not len(x) or t.shape!=(len(x),) or not np.isfinite(x).all() or not np.isfinite(t).all() or (t<=0).any() or (x<0).any() or (x>1).any(): raise ValueError('Invalid normalized aligned exposures')
    t=t[:,None,None,None]; radiance=x/t
    # Reject saturated channels, taper weights near clipping.
    w=np.clip((.99-x)/.09,0,1)*t*t/noise_variance(x,shot,read)
    den=w.sum(axis=0)
    fallback=radiance[np.argmin(t)]
    return np.divide((w*radiance).sum(axis=0),den,out=fallback.copy(),where=den>0),den>0

def white_balance(image, neutral):
    a=np.asarray(image,dtype=float); n=np.asarray(neutral,dtype=float)
    if a.ndim!=3 or a.shape[-1]!=3 or n.shape!=(3,) or not np.isfinite(a).all() or not np.isfinite(n).all() or (n<=0).any(): raise ValueError('Invalid neutral calibration')
    return a*(n[1]/n)

def lateral_ca(image, red_scale, blue_scale):
    a=np.asarray(image,dtype=np.float32)
    if a.ndim!=3 or a.shape[-1]!=3 or not np.isfinite(a).all() or not np.isfinite([red_scale,blue_scale]).all() or not all(.95<=s<=1.05 for s in (red_scale,blue_scale)): raise ValueError('Invalid measured scales')
    h,w=a.shape[:2]; y,x=np.indices((h,w),dtype=np.float32); cx=(w-1)/2; cy=(h-1)/2
    out=a.copy()
    for c,s in [(0,red_scale),(2,blue_scale)]:
        out[:,:,c]=cv2.remap(a[:,:,c],(x-cx)*s+cx,(y-cy)*s+cy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    return out

def airy_pixels(f_number, pitch_um=5.97, wavelength_um=.55):
    if not np.isfinite([f_number,pitch_um,wavelength_um]).all() or min(f_number,pitch_um,wavelength_um)<=0: raise ValueError('Invalid optics')
    return 2.44*wavelength_um*f_number/pitch_um

def motion_pixels(speed_px_s, exposure_s):
    if not np.isfinite([speed_px_s,exposure_s]).all() or min(speed_px_s,exposure_s)<0: raise ValueError('Invalid motion')
    return speed_px_s*exposure_s


def brown_conrady_map(points, focal_mm, calibration):
    """Map normalized ideal xy coordinates to distorted sensor coordinates.

    Calibration rows contain focal_mm, k1, k2, p1, p2, k3 in increasing order.
    """
    xy = np.asarray(points, float)
    rows = np.asarray(calibration, float)
    if (xy.ndim < 1 or xy.shape[-1] != 2 or not np.isfinite(xy).all()
            or rows.ndim != 2 or rows.shape[1] != 6 or not len(rows)
            or not np.isfinite(rows).all() or np.any(np.diff(rows[:, 0]) <= 0)
            or rows[0, 0] <= 0 or not rows[0, 0] <= focal_mm <= rows[-1, 0]):
        raise ValueError("Expected measured coefficients within the calibrated focal range")
    k1, k2, p1, p2, k3 = [np.interp(focal_mm, rows[:, 0], col) for col in rows[:, 1:].T]
    x, y = xy[..., 0], xy[..., 1]
    r2 = x*x+y*y
    scale = 1+r2*(k1+r2*(k2+r2*k3))
    out = np.stack((x*scale+2*p1*x*y+p2*(r2+2*x*x),
                    y*scale+p1*(r2+2*y*y)+2*p2*x*y), axis=-1)
    if not np.isfinite(out).all():
        raise ValueError("Distortion map exceeds numeric range")
    return out


def estimate_ca_scale(green_xy, color_xy, center_xy):
    """Estimate color/green radial scale from matched calibration chart points."""
    green, color = np.asarray(green_xy, float), np.asarray(color_xy, float)
    center = np.asarray(center_xy, float)
    if (green.shape != color.shape or green.ndim != 2 or green.shape[1] != 2
            or len(green) < 6 or center.shape != (2,) or not np.isfinite(center).all()
            or not np.isfinite(green).all() or not np.isfinite(color).all()):
        raise ValueError("Expected matched finite chart coordinates")
    origin, target = green-center, color-center
    radial = np.sum(origin**2, axis=1)
    valid = radial > .1*radial.max()
    if valid.sum() < 6 or np.linalg.matrix_rank(origin[valid]) < 2:
        raise ValueError("Insufficient radial coverage")
    scale = float(np.median(np.sum(origin[valid]*target[valid], axis=1)/radial[valid]))
    residual = float(np.sqrt(np.mean(np.sum((target[valid]-scale*origin[valid])**2, axis=1))))
    if not .95 <= scale <= 1.05:
        raise ValueError("Radial scale outside supported calibration range")
    return dict(scale=scale, rms_px=residual)


def ca_shift_field(shape, red_scale, blue_scale, *, pattern="RGGB"):
    """Return a tile callback for the source offset in sensor yx coordinates."""
    if (len(shape) != 2 or min(shape) < 2 or not np.isfinite([red_scale, blue_scale]).all()
            or not all(.95 <= s <= 1.05 for s in (red_scale, blue_scale))
            or pattern not in ("RGGB", "BGGR", "GRBG", "GBRG")):
        raise ValueError("Invalid CA calibration")
    center = (np.asarray(shape)-1)/2
    scales = {"R": red_scale, "G": 1., "B": blue_scale}
    return lambda y, x: np.array([scales[c]-1 for c in pattern])[:, None]*(np.array([y, x])-center)
