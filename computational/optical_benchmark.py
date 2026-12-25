"""Experimental linear-light bench tools; not ISO 12233 certification."""
import numpy as np


def cross_psf(patch, background, max_residual=.10):
    """Fit a centered 5-tap symmetric PSF to an unsaturated point-source patch.
    Caller supplies measured background and verifies point centering/exposure.
    Reject energy outside the cross or asymmetry beyond tolerance.
    """
    a=np.asarray(patch,dtype=float)
    if a.ndim!=2 or min(a.shape)<5 or any(n%2==0 for n in a.shape) or not np.isfinite(a).all() or not np.isfinite(background) or not 0<=background<1 or not 0<max_residual<=.2 or a.min()<0 or a.max()>=.98:
        raise ValueError('Invalid or saturated point patch')
    a=np.maximum(a-background,0); total=a.sum()
    if total<=0: raise ValueError('No point signal')
    a/=total; y,x=np.array(a.shape)//2
    neighbors=np.array([a[y-1,x],a[y+1,x],a[y,x-1],a[y,x+1]])
    weight=neighbors.mean(); fit=np.zeros_like(a);fit[y,x]=1-4*weight
    fit[y-1,x]=fit[y+1,x]=fit[y,x-1]=fit[y,x+1]=weight
    residual=np.abs(a-fit).sum()
    if weight>.08 or residual>max_residual: raise ValueError('PSF not represented by camera cross model')
    return float(weight),float(residual)


def mtf50(patch, slope, intercept, oversample=4):
    """Approximate slanted-edge MTF50 in cycles/pixel; known edge x=slope*y+intercept.
    Use linear monochrome data and an isolated edge. Return None if no crossing below Nyquist.
    """
    a=np.asarray(patch,dtype=float)
    if a.ndim!=2 or min(a.shape)<32 or not np.isfinite(a).all() or not np.isfinite([slope,intercept]).all() or not .05<=abs(slope)<=.5 or oversample!=4: raise ValueError('Invalid edge patch or geometry')
    y,x=np.indices(a.shape); d=(x-slope*y-intercept)/np.sqrt(1+slope*slope)
    bins=np.floor(d*oversample).astype(int)+32; ok=(bins>=0)&(bins<64)
    count=np.bincount(bins[ok],minlength=64)
    if (count<4).any(): raise ValueError('Insufficient edge sampling')
    esf=np.bincount(bins[ok],weights=a[ok],minlength=64)/count
    if abs(esf[-8:].mean()-esf[:8].mean())<.1: raise ValueError('Insufficient edge contrast')
    lsf=np.diff(esf)*np.hanning(63); spec=np.abs(np.fft.rfft(lsf,n=1024))
    if spec[0]<1e-9: raise ValueError('Invalid edge response')
    spec/=spec[0]; freq=np.fft.rfftfreq(1024,1/oversample)
    hits=np.flatnonzero((freq<=.5)&(spec<=.5))
    if not len(hits): return None
    i=hits[0]; return float(np.interp(.5,[spec[i],spec[i-1]],[freq[i],freq[i-1]]))
