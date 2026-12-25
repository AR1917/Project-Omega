"""Opt-in diagnostics for calibrated 2x reconstruction; no automatic master export."""
import hashlib
import numpy as np
import cv2
from reconstruction import reconstruct
from optical_benchmark import mtf50


def linear(a):
    a=np.asarray(a)
    if a.dtype!=np.float32 or a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<8 or not np.isfinite(a).all() or a.min()<0 or a.max()>1:
        raise ValueError('Normalized float32 linear RGB required')
    return a


def sampling(shifts, confidence, tolerance=.12):
    """Count independent supplied translations near each half-pixel phase."""
    s=np.asarray(shifts,float); c=np.asarray(confidence,float)
    if s.ndim!=2 or s.shape[1]!=2 or c.shape!=(len(s),) or not 4<=len(s)<=16 or not np.isfinite(s).all() or not np.isfinite(c).all() or np.any(abs(s)>64) or np.any((c<0)|(c>1)) or not 0<tolerance<=.2:
        raise ValueError('Invalid sampling calibration')
    q=np.rint(2*s); good=(abs(s-q/2)<=tolerance).all(axis=1)&(c>=.5)
    phases=(q.astype(int)%2); counts=[int(np.sum(good & (phases==[x,y]).all(axis=1))) for y in range(2) for x in range(2)]
    return dict(phase_counts=counts,all_phases=all(counts),usable=good.tolist())


def heldout(candidate, baseline, frame, shift, support, psf):
    """Forward-project both 2x grids using supplied high-grid PSF and translation.
    Only fully supported PSF footprints count; no independent resolution proof.
    """
    a,b,f=map(linear,(candidate,baseline,frame)); h,w=f.shape[:2]
    k=np.asarray(psf,np.float32); s=np.asarray(support); d=np.asarray(shift,float)
    if a.shape!=b.shape or a.shape!=(2*h,2*w,3) or s.shape!=a.shape[:2] or not np.isfinite(s).all() or np.any(s<0) or d.shape!=(2,) or not np.isfinite(d).all() or np.any(abs(d)>64) or k.ndim!=2 or any(n%2!=1 or n>15 for n in k.shape) or not np.isfinite(k).all() or np.any(k<0) or k.sum()<=0:
        raise ValueError('Invalid projection calibration')
    k=k/k.sum(); y,x=np.indices((h,w),dtype=np.float32); x=(2*(x+d[0])).astype(np.float32); y=(2*(y+d[1])).astype(np.float32);
    valid=cv2.erode((s>0).astype(np.uint8),np.ones(k.shape,np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0)
    mask=cv2.remap(valid.astype(np.float32),x,y,cv2.INTER_LINEAR)>.9999
    mask &= ((f>.02)&(f<.95)).all(axis=2)
    if mask.mean()<.5: raise ValueError('Insufficient independent supported samples')
    def err(z):
        p=cv2.remap(cv2.filter2D(z,-1,k),x,y,cv2.INTER_LINEAR)
        return float(np.mean((p[mask]-f[mask])**2,dtype=np.float64))
    e0,e1=err(b),err(a)
    return dict(baseline_mse=e0,candidate_mse=e1,coverage=float(mask.mean()),lower_error=e1<e0)


def texture(reference,candidate):
    """Reference-defined edge/texture masks; report attenuation and amplification separately."""
    a,b=map(linear,(reference,candidate))
    if a.shape!=b.shape: raise ValueError('Matched native grid required')
    g,h=[cv2.cvtColor(z,cv2.COLOR_RGB2GRAY) for z in (a,b)]
    def bands(z):
        low=cv2.GaussianBlur(z,(0,0),1.0); return z-low,low-cv2.GaussianBlur(z,(0,0),2.5)
    result={}
    for name,x,y in zip(('fine','medium'),bands(g),bands(h)):
        mask=abs(x)>.005
        if mask.sum()<16: result[name]=None; continue
        ratio=np.abs(y[mask])/abs(x[mask]); result[name]=dict(attenuated=float(np.mean(ratio<.8)),amplified=float(np.mean(ratio>1.25)),sign_reversed=float(np.mean(x[mask]*y[mask]<0)))
    return result


def optical_compare(reference,candidate,slope,intercept):
    """Same calibrated slanted edge; report MTF50 and overshoot, never auto-rank."""
    a,b=map(linear,(reference,candidate))
    if a.shape!=b.shape: raise ValueError('Matched edge patches required')
    g,h=[cv2.cvtColor(z,cv2.COLOR_RGB2GRAY) for z in (a,b)]
    y,x=np.indices(g.shape); d=(x-slope*y-intercept)/np.sqrt(1+slope*slope)
    if min((d<-5).sum(),(d>5).sum())<16: raise ValueError('Insufficient edge plateaus')
    lo,hi=sorted([float(np.median(g[d<-5])),float(np.median(g[d>5]))]); contrast=hi-lo
    if contrast<.1: raise ValueError('Insufficient contrast')
    def measure(z):
        edge=z[abs(d)<5]; return dict(mtf50=mtf50(z,slope,intercept),overshoot=float(max(0,edge.max()-hi,lo-edge.min())/contrast))
    return dict(reference=measure(g),candidate=measure(h))


def review(frames,shifts,confidence,holdout,holdout_shift,psf):
    """Independent frame excluded from reconstruction; review-only result."""
    a=[linear(f) for f in frames]; f=linear(holdout)
    if any(z.shape!=f.shape for z in a): raise ValueError('Matched frames required')
    hashes=[hashlib.sha256(z.tobytes()).digest() for z in a+[f]]
    if len(set(hashes))!=len(hashes): raise ValueError('Duplicate or leaked holdout frame')
    p=sampling(shifts,confidence)
    if not p['all_phases']: raise ValueError('Incomplete subpixel phase coverage')
    if tuple(shifts[0])!=(0,0) or not p['usable'][0]: raise ValueError('First frame must anchor the reference grid')
    out,s=reconstruct(a,shifts,[c if ok else 0 for c,ok in zip(confidence,p['usable'])],tolerance=.12)
    y,x=np.indices(out.shape[:2],dtype=np.float32)
    base=cv2.remap(a[0],x/2,y/2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    out[s==0]=base[s==0]
    report=dict(sampling=p,projection=heldout(out,base,f,holdout_shift,s,psf),texture=texture(base,out),supported_fraction=float(np.mean(s>0)),automatic_master_export=False)
    return out,s,report
