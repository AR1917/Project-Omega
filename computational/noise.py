"""Aligned, equal-exposure linear RGB stack with calibrated scalar noise weights."""
import numpy as np

def weighted_stack(frames, variances, sigma=4):
    x=np.asarray(frames,dtype=np.float64); v=np.asarray(variances,dtype=np.float64)
    if x.ndim!=4 or x.shape[-1]!=3 or not len(x) or v.shape!=(len(x),) or not np.isfinite(v).all() or (v<=0).any() or not np.isfinite(sigma) or sigma<=0: raise ValueError('Invalid stack or noise variance')
    valid=np.isfinite(x).all(axis=-1,keepdims=True)
    if not valid[0].all(): raise ValueError('Reference must be finite')
    center=np.nanmedian(np.where(valid,x,np.nan),axis=0)
    ok=valid & (np.max(np.abs(x-center),axis=-1,keepdims=True)<=sigma*np.sqrt(v[:,None,None,None]+np.median(v)))
    w=np.where(ok,v.min()/v[:,None,None,None],0)
    den=w.sum(axis=0)
    return np.divide((np.where(valid,x,0)*w).sum(axis=0),den,out=x[0].copy(),where=den>0).astype(np.float32)
