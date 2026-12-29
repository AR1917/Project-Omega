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


def slanted_edge_mtf(image, edges, *, half_width=12, oversample=4):
    """Measure MTF50/10 for labeled edges given a point and normal angle.

    Each entry is (x, y, normal_degrees) in the supplied linear ROI.
    """
    a = np.asarray(image, float)
    if (a.ndim != 2 or min(a.shape) < 16 or not np.isfinite(a).all()
            or type(half_width) is not int or not 4 <= half_width <= 64
            or type(oversample) is not int or not 2 <= oversample <= 8):
        raise ValueError("Invalid edge ROI or sampling")
    yy, xx = np.indices(a.shape)
    count = 2*half_width*oversample
    nfft = max(4096, 2*count)
    frequency = np.arange(nfft//2+1)*oversample/nfft
    results = {}
    for name, (x, y, angle) in edges.items():
        if not np.isfinite([x, y, angle]).all() or not (0 <= x < a.shape[1] and 0 <= y < a.shape[0]):
            raise ValueError("Edge outside the ROI")
        theta = np.deg2rad(angle)
        distance = (xx-x)*np.cos(theta)+(yy-y)*np.sin(theta)
        bins = np.floor((distance+half_width)*oversample).astype(int)
        active = (bins >= 0)&(bins < count)
        occupancy = np.bincount(bins[active], minlength=count)
        if np.any(occupancy == 0):
            raise ValueError("Edge angle or crop leaves empty sampling bins")
        values = np.bincount(bins[active], a[active], minlength=count)/occupancy
        if abs(values[-oversample:].mean()-values[:oversample].mean()) < 1e-9:
            raise ValueError("Insufficient edge contrast")
        lsf = np.diff(values)*np.hanning(count-1)
        response = np.abs(np.fft.rfft(lsf, nfft))
        if response[0] <= 1e-9:
            raise ValueError("Invalid edge spread")
        response /= response[0]
        crossings = {}
        for key, threshold in (("mtf50", .5), ("mtf10", .1)):
            hit = np.flatnonzero((response <= threshold)&(frequency <= .5))
            if not len(hit):
                crossings[key] = None
            else:
                k = hit[0]
                crossings[key] = float(np.interp(threshold, response[k-1:k+1][::-1], frequency[k-1:k+1][::-1]))
        results[name] = crossings
    return results
