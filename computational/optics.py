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
