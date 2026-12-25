"""Offline aligned linear RGB focus fusion; no camera control."""
import numpy as np
import cv2

def fuse(frames, radius=3):
    if not frames or not isinstance(radius,int) or not 1<=radius<=15:
        raise ValueError('Invalid frames or radius')
    ref=np.asarray(frames[0],np.float32)
    if ref.ndim!=3 or ref.shape[2]!=3 or min(ref.shape[:2])<3 or not np.isfinite(ref).all():
        raise ValueError('Invalid reference')
    scores=[]; images=[]
    for frame in frames:
        a=np.asarray(frame,np.float32)
        if a.shape!=ref.shape: raise ValueError('Shape mismatch')
        valid=np.isfinite(a).all(axis=2)
        safe=np.where(valid[...,None],a,ref)
        gray=cv2.cvtColor(safe,cv2.COLOR_RGB2GRAY)
        detail=cv2.Laplacian(cv2.GaussianBlur(gray,(3,3),0.6),cv2.CV_32F)
        score=cv2.boxFilter(detail**2,-1,(2*radius+1,)*2)
        score[~valid]=0
        scores.append(score); images.append(safe)
    s=np.stack(scores); peak=s.max(axis=0)
    weights=(s/np.maximum(peak,1e-12))**4
    den=weights.sum(axis=0)
    out=np.zeros_like(ref)
    for a,w in zip(images,weights): out+=a*w[...,None]
    return np.divide(out,den[...,None],out=ref.copy(),where=den[...,None]>1e-8)
