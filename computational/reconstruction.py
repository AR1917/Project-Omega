"""Experimental desktop linear RGB reconstruction. No native camera calls."""
import numpy as np
import cv2
from optics import hdr, noise_variance, lateral_ca, white_balance

def rgb(a):
    a=np.asarray(a)
    if a.dtype.kind not in "uif" or (a.size and np.max(a)>np.finfo(np.float32).max):
        raise ValueError("Expected real samples representable as float32")
    a=a.astype(np.float32,copy=False)
    if a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<3 or not np.isfinite(a).all() or (a<0).any():
        raise ValueError('Expected finite nonnegative linear RGB')
    return a

def translation(reference, frame, min_response=.35, max_shift=16):
    a,b=rgb(reference),rgb(frame)
    if a.shape!=b.shape or not 0<min_response<=1 or not 0<max_shift<=64: raise ValueError('Invalid alignment inputs')
    g,h=[cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in (a,b)]
    if min(g.std(),h.std())<1e-5: raise ValueError('Insufficient texture')
    window=cv2.createHanningWindow((g.shape[1],g.shape[0]),cv2.CV_32F)
    (dx,dy),response=cv2.phaseCorrelate(g,h,window)
    if not np.isfinite([dx,dy,response]).all() or response<min_response or max(abs(dx),abs(dy))>max_shift: raise ValueError('Unreliable registration')
    return (-dx,-dy),min(1.,response)

def reconstruct(frames, shifts, confidence, tolerance=.18):
    """2x grid; reject samples far from target grid, return support weights.
    Requires static scene, equal exposure, calibrated translations; no invented detail claim."""
    if not 4<=len(frames)<=16 or len(frames)!=len(shifts) or len(frames)!=len(confidence) or not 0<tolerance<=.25: raise ValueError('Invalid reconstruction inputs')
    a=rgb(frames[0]); h,w=a.shape[:2]; y,x=np.indices((h,w)); total=np.zeros((2*h,2*w,3),np.float32); weights=np.zeros((2*h,2*w),np.float32)
    for f,(dx,dy),c in zip(frames,shifts,confidence):
        f=rgb(f)
        if f.shape!=a.shape or not np.isfinite([dx,dy,c]).all() or not 0<=c<=1 or max(abs(dx),abs(dy))>64: raise ValueError('Invalid sample')
        xx=2*(x+dx); yy=2*(y+dy); ix=np.rint(xx).astype(int); iy=np.rint(yy).astype(int)
        ok=(abs(xx-ix)<=2*tolerance)&(abs(yy-iy)<=2*tolerance)&(ix>=0)&(ix<2*w)&(iy>=0)&(iy<2*h)
        np.add.at(total,(iy[ok],ix[ok]),f[ok]*c); np.add.at(weights,(iy[ok],ix[ok]),c)
    out=cv2.resize(a,(2*w,2*h),interpolation=cv2.INTER_LINEAR)
    np.divide(total,weights[...,None],out=out,where=weights[...,None]>0)
    return out,weights

def deconvolve(image, psf, iterations=5):
    """Bounded Richardson-Lucy with measured symmetric PSF and reflective edges."""
    a=rgb(image); k=np.asarray(psf,np.float32)
    if k.ndim!=2 or any(n%2!=1 or n>31 for n in k.shape) or not np.isfinite(k).all() or (k<0).any() or k.sum()<=0 or not np.allclose(k,k[::-1,::-1]) or not isinstance(iterations,int) or not 1<=iterations<=12: raise ValueError('Invalid symmetric PSF or iteration count')
    k=k/k.sum(); out=a.copy(); ceiling=max(float(a.max())*1.5,1e-6)
    for _ in range(iterations):
        blurred=cv2.filter2D(out,-1,k,borderType=cv2.BORDER_REFLECT_101)
        ratio=a/np.maximum(blurred,1e-7)
        out=np.clip(out*cv2.filter2D(ratio,-1,k,borderType=cv2.BORDER_REFLECT_101),0,ceiling)
    return out

def deghost_hdr(frames, exposure, shot, read, reference=0, sigma=5):
    x=np.asarray(frames,dtype=float); t=np.asarray(exposure,dtype=float)
    merged,support=hdr(x,t,shot,read)
    if not isinstance(reference,int) or not 0<=reference<len(x) or not np.isfinite(sigma) or sigma<=0: raise ValueError('Invalid reference or sigma')
    r=x/t[:,None,None,None]; v=noise_variance(x,shot,read)/t[:,None,None,None]**2
    usable=(x[reference]>.02)&(x[reference]<.95)
    comparable=(x>.02)&(x<.95)&usable
    disagreement=np.any(comparable & (abs(r-r[reference])>sigma*np.sqrt(v+v[reference])),axis=(0,3))
    # Keep whole RGB reference in moving regions only if all channels usable.
    fallback=disagreement & usable.all(axis=-1)
    merged=np.where(fallback[...,None],r[reference],merged)
    return merged,support,disagreement

def neutral_awb(image):
    """Conservative gray-world estimate, not a scene/illuminant classifier."""
    a=rgb(image); lo=a.min(axis=-1); hi=a.max(axis=-1)
    mask=(lo>.05)&(hi<.9)&((hi-lo)/np.maximum(hi,1e-6)<.25)
    if mask.sum()<max(16,.02*mask.size): raise ValueError('Insufficient neutral candidates')
    neutral=np.median(a[mask],axis=0); gains=neutral[1]/neutral
    if (gains<.75).any() or (gains>1.33).any(): raise ValueError('Uncertain white balance')
    return white_balance(a,neutral),gains

def focus_distances(near_m,far_m,f_mm,aperture,coc_mm=.012,overlap=.5,max_frames=64):
    """Thin-lens approximate diopter spacing, no motor control. Infinity allowed."""
    if not np.isfinite([near_m,f_mm,aperture,coc_mm,overlap]).all() or not near_m>f_mm/1000 or not far_m>=near_m or min(f_mm,aperture,coc_mm)<=0 or not 0<overlap<1 or not isinstance(max_frames,int) or not 2<=max_frames<=256: raise ValueError('Invalid focus plan')
    # Conservative near-distance correction to approximate DOF in reciprocal distance.
    step=2*1000*aperture*coc_mm/f_mm**2*(1-f_mm/(1000*near_m))*(1-overlap)
    start,end=1/near_m,1/far_m; n=int(np.ceil((start-end)/step))+1
    if n>max_frames: raise ValueError('Frame budget insufficient')
    d=np.linspace(start,end,n); return np.divide(1,d,out=np.full_like(d,np.inf),where=d>0)

def profile_scales(profile,lens,focal_mm):
    """Interpolate measured CA scales only inside calibrated focal range."""
    if profile.get('lens')!=lens or not np.isfinite(focal_mm): raise ValueError('Lens mismatch')
    p=np.asarray(profile['samples'],float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all() or (np.diff(p[:,0])<=0).any() or (p[:,1:]<.95).any() or (p[:,1:]>1.05).any() or not p[0,0]<=focal_mm<=p[-1,0]: raise ValueError('Invalid or out-of-range calibration')
    return tuple(np.interp(focal_mm,p[:,0],p[:,i]) for i in (1,2))

def process(image, *, profile=None,lens=None,focal_mm=None,awb=False,psf=None):
    """Explicit desktop pipeline; defaults to no modification. No file writes."""
    a=rgb(image).copy()
    if profile is not None: a=lateral_ca(a,*profile_scales(profile,lens,focal_mm))
    if awb: a,_=neutral_awb(a)
    if psf is not None: a=deconvolve(a,psf)
    return a
