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


def fit_poisson_gaussian(darks, flat_pairs, *, white, min_r2=.9):
    """Fit temporal variance in DN using matched darks and repeated flat pairs."""
    darks = np.asarray(darks, dtype=float)
    if (darks.ndim != 3 or len(darks) < 3 or darks[0].size < 256
            or not np.isfinite(darks).all() or not np.isfinite(white)
            or not 0 < white or darks.min() < 0 or darks.max() >= white
            or not 0 <= min_r2 <= 1):
        raise ValueError("Expected at least three unclipped matched dark frames")
    black = float(darks.mean())
    read_variance = float(np.var(darks, axis=0, ddof=1).mean())
    signals, variances = [], []
    for first, second in flat_pairs:
        a, b = np.asarray(first, float), np.asarray(second, float)
        if (a.shape != darks.shape[1:] or b.shape != a.shape
                or not np.isfinite(a).all() or not np.isfinite(b).all()
                or min(a.min(), b.min()) < 0 or max(a.max(), b.max()) >= white
                or abs(a.mean()-b.mean()) > .005*white):
            raise ValueError("Incompatible flat pair")
        signals.append((a.mean()+b.mean())/2-black)
        variances.append(np.var(a-b, ddof=1)/2)
    x, y = np.asarray(signals), np.asarray(variances)
    if len(x) < 3 or np.any(x <= 0) or np.ptp(x) < .1*white:
        raise ValueError("Need three flat levels spanning at least 10% of white")
    shot_gain = x @ (y-read_variance) / (x @ x)
    total = np.sum((y-y.mean())**2)
    r2 = 1 - np.sum((y-read_variance-shot_gain*x)**2)/total if total else 0.
    if shot_gain < 0 or read_variance <= 0 or r2 < min_r2:
        raise ValueError("Rejected nonphysical or poor noise fit")
    return dict(read_dn=float(np.sqrt(read_variance)), shot_gain=float(shot_gain),
                r2=float(r2), black_dn=black, levels=len(x))
