"""Reference-safe HDR on matched, independently calibrated RAW mosaics."""
import numpy as np


def merge_radiance(frames, exposure, variance, *, white, black=0, moving=None):
    """Return floating radiance and a validity map.

    Exposure ratios are relative to the reference. Variance is in source
    signal codes squared. Moving pixels use only the reference exposure.
    Saturated fallback codes are retained for inspection with validity false.
    """
    frames = [np.asarray(f) for f in frames]
    e, v = np.asarray(exposure,float), np.asarray(variance,float)
    if (len(frames)<2 or e.shape!=(len(frames),) or v.shape!=e.shape
            or not np.isfinite(e).all() or not np.isfinite(v).all() or e[0]!=1
            or np.any((e<1e-6)|(e>1e6)) or np.any((v<1e-9)|(v>1e12))
            or not 0<=black<white<=65535):
        raise ValueError("Expected calibrated ratios and variances")
    ref = frames[0]
    if ref.ndim!=2 or any(f.shape!=ref.shape or f.dtype!=np.uint16 for f in frames):
        raise ValueError("Expected matched uint16 CFA mosaics")
    if moving is None:
        moving = np.zeros(ref.shape,bool)
    if moving.shape!=ref.shape or moving.dtype!=bool:
        raise ValueError("Expected a Boolean motion map")
    total = np.zeros(ref.shape,float)
    precision = np.zeros_like(total)
    for i,(frame,ratio,var) in enumerate(zip(frames,e,v)):
        usable = (frame<white) & (frame>=black)
        if i:
            usable &= ~moving
        weight = np.where(usable,ratio**2/var,0.)
        total += (frame.astype(float)-black)/ratio*weight
        precision += weight
    fallback = np.maximum(0,ref.astype(float)-black)
    return np.divide(total,precision,out=fallback,where=precision>0),precision>0


def advise_bracket(mosaic, exposure_s, max_exposure_s, *, white, black=0, minimum_s=1/8000):
    """Recommend shutter-only candidates for manual review at fixed ISO/aperture."""
    if (mosaic.ndim!=2 or mosaic.dtype!=np.uint16 or min(mosaic.shape)<4
            or not np.isfinite([exposure_s,max_exposure_s,minimum_s]).all()
            or not 0<minimum_s<=exposure_s<=max_exposure_s
            or not 0<=black<white<=65535):
        raise ValueError("Need a valid reference mosaic and measured exposure budget")
    phases = [mosaic[y::2,x::2] for y,x in np.ndindex(2,2)]
    fractions = [float(np.mean(p>=white)) for p in phases]
    unclipped = [p[(p>=black)&(p<white)].astype(float)-black for p in phases]
    shadow = [float(np.percentile(p,10)/(white-black)) if p.size else None for p in unclipped]
    short = max(minimum_s,exposure_s/4) if max(fractions)>=.001 else exposure_s
    longest = min(max_exposure_s,exposure_s*4)
    image_limited = any(s is not None and s<.02 for s in shadow)
    long = longest if image_limited and longest>=exposure_s*1.25 else exposure_s
    return dict(anchor_s=exposure_s, candidates_s=sorted(set((short,exposure_s,long))),
                phase_clipping=fractions, phase_shadow_fraction=shadow,
                highlight_probe_required=bool(max(fractions)>=.001),
                shadow_limited_by_motion=bool(image_limited and long==exposure_s))
