"""Optional offline linear RGB detail processing; never modifies inputs."""
import numpy as np
import cv2

def refine(image, strength=.35, noise=.003):
    a=np.asarray(image,dtype=np.float32)
    if a.ndim!=3 or a.shape[2]!=3 or not np.isfinite(a).all() or not 0<=strength<=1 or not 0<=noise<=.1: raise ValueError('Invalid image or parameters')
    lum=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    base=cv2.GaussianBlur(lum,(0,0),.85)
    detail=lum-base
    gain=np.maximum(np.abs(detail)-3*noise,0)*np.sign(detail)*strength
    # Bound sharpening to local luminance extrema to avoid new halos.
    k=np.ones((3,3),np.uint8)
    target=np.clip(lum+gain,cv2.erode(lum,k),cv2.dilate(lum,k))
    return np.maximum(a+(target-lum)[...,None],0)

def drizzle(frames, shifts):
    """2x translation-only shift-and-add prototype; shifts in source pixels.
    Requires calibrated subpixel shifts, static scene and matched exposure.
    Returns image and coverage mask; uncovered pixels use interpolated reference.
    """
    if len(frames)!=len(shifts) or len(frames)<4: raise ValueError('Need four or more frames and shifts')
    a=np.asarray(frames[0],np.float32); h,w,c=a.shape
    if c!=3 or not np.isfinite(a).all(): raise ValueError('Invalid RGB')
    total=np.zeros((2*h,2*w,3),np.float32); count=np.zeros((2*h,2*w),np.float32)
    y,x=np.indices((h,w))
    for f,(dx,dy) in zip(frames,shifts):
        f=np.asarray(f,np.float32)
        if f.shape!=a.shape or not np.isfinite(f).all() or not np.isfinite([dx,dy]).all(): raise ValueError('Invalid frame or shift')
        xx=np.rint(2*(x+dx)).astype(int); yy=np.rint(2*(y+dy)).astype(int)
        ok=(xx>=0)&(xx<2*w)&(yy>=0)&(yy<2*h)
        np.add.at(total,(yy[ok],xx[ok]),f[ok]); np.add.at(count,(yy[ok],xx[ok]),1)
    out=cv2.resize(a,(2*w,2*h),interpolation=cv2.INTER_LINEAR)
    np.divide(total,count[...,None],out=out,where=count[...,None]>0)
    return out,count>0
