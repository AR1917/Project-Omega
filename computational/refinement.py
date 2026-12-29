"""Desktop prototypes, linear RGB/CFA; measured calibration only."""
import numpy as np
import cv2
from reconstruction import rgb

def tiled(image, operation, rows=128, halo=0, out=None):
    a=np.asarray(image)
    if a.ndim!=3 or a.shape[-1]!=3 or not isinstance(rows,int) or rows<1 or not isinstance(halo,int) or halo<0: raise ValueError('Invalid tile geometry')
    if out is None: out=np.empty(a.shape,np.float32)
    if out.shape!=a.shape or np.shares_memory(a,out) or not np.issubdtype(out.dtype,np.floating): raise ValueError('Invalid destination')
    if not np.isfinite(a).all(): raise ValueError("Non-finite source")
    for y in range(0,len(a),rows):
        end=min(y+rows,len(a)); lo=max(0,y-halo); hi=min(len(a),end+halo)
        b=np.asarray(operation(a[lo:hi].copy()))
        if b.shape!=a[lo:hi].shape or not np.isfinite(b).all(): raise ValueError('Invalid tile result')
        if np.max(np.abs(b),initial=0)>np.finfo(out.dtype).max: raise ValueError("Tile result exceeds destination range")
        out[y:end]=b[y-lo:end-lo]
    return out

def denoise(image, sigma_color=.03, radius=3):
    a=rgb(image)
    if not 1<=radius<=8 or not isinstance(radius,int) or not np.isfinite(sigma_color) or sigma_color<=0: raise ValueError('Invalid denoise parameters')
    return cv2.bilateralFilter(a,2*radius+1,sigma_color,radius)

def pattern_correct(cfa, dark, row_bias=None, col_bias=None):
    a=np.asarray(cfa,np.float32); d=np.asarray(dark,np.float32)
    if a.ndim!=2 or a.shape!=d.shape or not np.isfinite(a).all() or not np.isfinite(d).all(): raise ValueError('Invalid measured dark')
    out=a-d
    for bias,n,axis in [(row_bias,a.shape[0],0),(col_bias,a.shape[1],1)]:
        if bias is not None:
            b=np.asarray(bias,np.float32)
            if b.shape!=(n,) or not np.isfinite(b).all(): raise ValueError('Invalid measured residual bias')
            out-=b[:,None] if axis==0 else b[None,:]
    return out

def recover_highlights(image, ratios, clip=.99):
    """Estimate only missing channels using measured local RGB ratios; return estimate mask."""
    a=rgb(image); r=np.asarray(ratios,np.float32)
    if r.shape!=(3,) or not np.isfinite(r).all() or (r<=0).any() or not 0<clip<=1: raise ValueError('Invalid highlight calibration')
    valid=a<clip; n=valid.sum(axis=-1); level=np.sum(np.where(valid,a/r,0),axis=-1)/np.maximum(n,1)
    mask=(~valid)&(n[...,None]>0)&(level[...,None]*r>=a)
    return np.where(mask,level[...,None]*r,a),mask

def lens_correct(image,k1=0.,k2=0.,v1=0.,v2=0.):
    """Measured normalized radial inverse-map coefficients and gain; no invented lens profile."""
    a=rgb(image)
    if not np.isfinite([k1,k2,v1,v2]).all() or max(abs(k1),abs(k2),abs(v1),abs(v2))>1: raise ValueError('Invalid calibration')
    h,w=a.shape[:2]; y,x=np.indices((h,w),dtype=np.float32); cx=(w-1)/2; cy=(h-1)/2; scale=float(np.hypot(cx,cy)); r2=((x-cx)**2+(y-cy)**2)/scale**2
    radial=1+k1*r2+k2*r2*r2; gain=1+v1*r2+v2*r2*r2
    if np.any(radial<=0) or np.any(1+3*k1*r2+5*k2*r2*r2<=0) or np.any(gain<=0) or np.any(gain>3): raise ValueError('Invalid radial map or gain')
    xx=(x-cx)*radial+cx; yy=(y-cy)*radial+cy
    # Correct illumination in sensor coordinates before resampling.
    out=cv2.remap((a*gain[...,None]).astype(np.float32),xx.astype(np.float32),yy.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    return out,(xx>=0)&(xx<=w-1)&(yy>=0)&(yy<=h-1)

def focus_refine(frames, radius=3):
    """Hard winner in strong-detail regions, median label smoothing; experimental halo mitigation."""
    if not 2<=len(frames)<=16 or not isinstance(radius,int) or not 1<=radius<=8: raise ValueError('Invalid focus stack')
    a=[rgb(f) for f in frames]
    if any(f.shape!=a[0].shape for f in a): raise ValueError('Shape mismatch')
    scores=[]
    for f in a:
        g=cv2.cvtColor(f,cv2.COLOR_RGB2GRAY); d=cv2.Laplacian(cv2.GaussianBlur(g,(3,3),.6),cv2.CV_32F)
        scores.append(cv2.boxFilter(d*d,-1,(2*radius+1,)*2))
    s=np.stack(scores); labels=np.argmax(s,axis=0).astype(np.uint8); labels=cv2.medianBlur(labels,3)
    out=a[0].copy()
    for i,f in enumerate(a): out[labels==i]=f[labels==i]
    return out,labels
