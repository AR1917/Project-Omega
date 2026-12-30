"""Offline CFA calibration from matched darks and uniform flat captures."""
import numpy as np


def _stack(data):
    a = np.asarray(data)
    if a.ndim!=3 or a.dtype!=np.uint16 or len(a)<3 or min(a.shape[1:])<8:
        raise ValueError("Need at least three matched uint16 CFA frames")
    return a


def fit_defects(darks, flats, *, white, persistence=.8, weak_ratio=.3):
    """Detect persistent hot and weak sensor sites in the original CFA lattice."""
    d,f = _stack(darks),_stack(flats)
    if (d.shape[1:]!=f.shape[1:] or not 0<white<=65535
            or not .5<persistence<=1 or not 0<weak_ratio<.75):
        raise ValueError("Invalid calibration geometry or thresholds")
    if any(np.array_equal(a,b) for stack in (d,f) for i,a in enumerate(stack) for b in stack[:i]):
        raise ValueError("Calibration observations must be independent")
    hot = np.zeros(d.shape[1:],bool)
    weak = np.zeros_like(hot)
    transient = np.zeros_like(hot)
    for y,x in np.ndindex(2,2):
        ds,fs = d[:,y::2,x::2],f[:,y::2,x::2]
        levels = np.median(ds,axis=(1,2),keepdims=True)
        residual = ds.astype(float)-levels
        spread = 1.4826*np.median(abs(residual),axis=(1,2),keepdims=True)
        if np.any(levels>=white*.25):
            raise ValueError("Dark pedestal exceeds the calibration range")
        votes = (residual>6*np.maximum(spread,1)).mean(axis=0)
        phase = np.s_[y::2,x::2]
        hot[phase] = votes>=persistence
        transient[phase] = (votes>0)&(votes<persistence)
        baseline = np.median(ds,axis=0)
        corrected = fs.astype(float)-baseline
        usable = fs<white
        if np.any(usable.mean(axis=(1,2))<.95):
            raise ValueError("Too many clipped flat samples")
        median = np.nanmedian(np.where(usable,corrected,np.nan),axis=(1,2),keepdims=True)
        if np.any(median<.08*white) or np.any(median>.9*white):
            raise ValueError("Flat illumination outside the supported range")
        weak[phase] = (usable & (corrected<median*weak_ratio)).mean(axis=0)>=persistence
    defects = hot|weak
    return dict(hot=hot,weak=weak,transient_dark=transient,defects=defects,
                bad_rows=np.flatnonzero(defects.mean(1)>=.65).tolist(),
                bad_columns=np.flatnonzero(defects.mean(0)>=.65).tolist())


def repair_defects(mosaic, defects, *, white, auxiliary=None, support=None):
    """Repair only calibrated sites using a registered source or same-phase neighbors."""
    a = np.asarray(mosaic)
    mask = np.asarray(defects)
    if (a.ndim!=2 or a.dtype!=np.uint16 or a.shape!=mask.shape or mask.dtype!=bool
            or not 0<white<=65535):
        raise ValueError("Expected one uint16 CFA mosaic and matching mask")
    if auxiliary is not None and (auxiliary.shape!=a.shape or auxiliary.dtype!=a.dtype
                                  or support is None or support.shape!=a.shape or support.dtype!=bool):
        raise ValueError("Auxiliary must already share CFA phase and calibration, with explicit support")
    out = a.copy()
    # Provenance codes are 0 unchanged, 1 same-phase estimate and 2 auxiliary.
    provenance = np.zeros(a.shape,np.uint8)
    h,w = a.shape
    for y,x in zip(*np.nonzero(mask)):
        if auxiliary is not None and support[y,x] and auxiliary[y,x]<white:
            out[y,x] = auxiliary[y,x]
            provenance[y,x] = 2
            continue
        neighbors = [(yy,xx) for yy in range(max(y%2,y-4),min(h,y+5),2)
                     for xx in range(max(x%2,x-4),min(w,x+5),2)
                     if not mask[yy,xx] and a[yy,xx]<white]
        if len(neighbors)>=4:
            out[y,x] = np.rint(np.median([a[yy,xx] for yy,xx in neighbors]))
            provenance[y,x] = 1
    return out, provenance


def qualify_phase_noise(darks, flats, holdout_darks, holdout_flats, *, white,
                        max_relative_error=.2):
    """Fit four CFA noise models and require held-out dark and flat agreement.

    Flat pairs must be uniform, matched-ISO and ordered as (A, B) observations.
    The report qualifies only the sampled signal interval.
    """
    if __package__:
        from .noise import fit_poisson_gaussian
    else:
        from noise import fit_poisson_gaussian
    dark, control = _stack(darks),_stack(holdout_darks)
    fitted, checked = np.asarray(flats),np.asarray(holdout_flats)
    shape = dark.shape[1:]
    if (control.shape[1:]!=shape or not 0<white<=65535 or control.max()>=white
            or not 0<max_relative_error<1 or any(
                a.ndim!=4 or a.shape[1:]!=(2,*shape) or a.dtype!=np.uint16 or not len(a)
                for a in (fitted,checked))):
        raise ValueError("Expected matched dark stacks and flat pairs")
    train = [*dark,*fitted.reshape(-1,*shape)]
    test = [*control,*checked.reshape(-1,*shape)]
    if any(np.array_equal(a,b) for a in train for b in test):
        raise ValueError("Holdout contains a fitting observation")
    results = []
    for y,x in np.ndindex(2,2):
        ds,cs = dark[:,y::2,x::2],control[:,y::2,x::2]
        f,c = fitted[:,:,y::2,x::2],checked[:,:,y::2,x::2]
        fit = fit_poisson_gaussian(ds,f,white=white)
        black,read_variance = fit["black_dn"],fit["read_dn"]**2
        interval = np.mean(f,axis=(1,2,3))-black
        levels = np.mean(c,axis=(1,2,3))-black
        if (c.max()>=white or np.any(abs(c[:,0].mean((1,2))-c[:,1].mean((1,2)))>.005*white)
                or min(levels)<min(interval) or max(levels)>max(interval)):
            raise ValueError("Holdout is clipped, unmatched or outside the calibrated range")
        predicted = np.r_[read_variance,read_variance+fit["shot_gain"]*levels]
        observed = np.r_[np.var(cs.astype(float),axis=0,ddof=1).mean(),
                        np.var(c[:,0].astype(float)-c[:,1],axis=(1,2),ddof=1)/2]
        errors = abs(predicted-observed)/predicted
        results.append(dict(phase_yx=[y,x],model=fit, fitted_signal_dn=[float(min(interval)),float(max(interval))],
                            holdout_relative_error=errors.tolist(),
                            holdout_black_drift_dn=float(cs.mean()-black),
                            qualified=bool(errors.max()<=max_relative_error)))
    return dict(qualified=all(r["qualified"] for r in results),phases=results)
