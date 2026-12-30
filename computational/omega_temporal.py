"""Experimental calibrated temporal fusion of already aligned RAW samples."""
import cv2
import numpy as np


def matched_stack(frames, variances, *, white, support=None, motion=None, sigma=4):
    """Use per-pixel inverse variance in sensor DN.

    All samples must already share Bayer phase, exposure and black level.
    Caller-supplied motion masks protect the reference even if samples agree.
    Reported variance assumes independent observations.
    """
    frames = [np.asarray(a) for a in frames]
    variances = [np.asarray(v,dtype=float) for v in variances]
    if (len(frames)<2 or len(frames)!=len(variances) or not 0<white<=65535
            or not np.isfinite(sigma) or sigma<=0):
        raise ValueError("Invalid calibrated observations")
    ref = frames[0]
    if (ref.ndim!=2 or not ref.size or any(f.shape!=ref.shape or f.dtype!=np.uint16 for f in frames)
            or any(v.shape not in ((),ref.shape) or not np.isfinite(v).all() or np.any(v<=0)
                   or np.any(v<1e-12) or np.any(v>1e12) for v in variances)):
        raise ValueError("Need comparable uint16 mosaics and positive calibrated variances")
    if support is not None and (len(support)!=len(frames) or any(
            m.shape!=ref.shape or m.dtype!=bool for m in support)):
        raise ValueError("Need one Boolean support mask per frame")
    if motion is None:
        motion = np.zeros(ref.shape,bool)
    if motion.shape!=ref.shape or motion.dtype!=bool:
        raise ValueError("Invalid motion mask")
    protected = cv2.dilate(motion.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
    valid_ref = ref<white
    if support is not None:
        valid_ref &= support[0]
    weighted_delta = np.zeros(ref.shape,dtype=np.float64)
    ref_weight = np.where(valid_ref,1/variances[0],0.)
    weight_sum = ref_weight.copy()
    weight_sq = ref_weight**2
    for i,(frame,var) in enumerate(zip(frames[1:],variances[1:]),1):
        delta = frame.astype(float)-ref
        accepted = valid_ref & ~protected & (frame<white) & (abs(delta)<=sigma*np.sqrt(variances[0]+var))
        if support is not None:
            accepted &= support[i]
        weight = np.where(accepted,1/var,0.)
        weight_sum += weight
        weight_sq += weight**2
        weighted_delta += weight*delta
        # Use the original reference as the center for consistent rejection.

    fused = ref+np.divide(weighted_delta,weight_sum,out=np.zeros_like(weighted_delta),where=weight_sum>0)
    n_eff = np.divide(weight_sum**2,weight_sq,out=np.zeros_like(weight_sum),where=weight_sq>0)
    mean_variance = np.divide(1.,weight_sum,out=np.full_like(weight_sum,np.nan),where=weight_sum>0)
    return fused, n_eff, mean_variance


def multiscale_update(reference, candidate, eligible, uncertainties, thresholds):
    """Filter a supported temporal correction independently on each CFA phase.

    Two telescoping bands use a symmetric 5-tap kernel. Reject each correction
    whose footprint crosses an unsupported site and preserve reference detail
    in any band with inadequate alignment confidence.
    """
    ref, fused = np.asarray(reference), np.asarray(candidate)
    if (ref.ndim!=2 or min(ref.shape)<5 or ref.shape!=fused.shape or eligible.shape!=ref.shape
            or eligible.dtype!=bool or not np.isfinite(ref).all() or not np.isfinite(fused).all()
            or np.shape(uncertainties)!=(2,) or np.shape(thresholds)!=(2,)
            or not np.isfinite(uncertainties).all() or not np.isfinite(thresholds).all()
            or np.any(np.asarray(uncertainties)<0) or np.any(np.asarray(thresholds)<=0)):
        raise ValueError("Invalid phase support or band confidence")
    confidence = np.clip(1-np.asarray(uncertainties)/thresholds,0,1)
    output = ref.astype(float).copy()
    band_totals = np.zeros(2)
    kernel = np.array([1,4,6,4,1],float)/16
    for y,x in np.ndindex(2,2):
        patch = np.s_[y::2,x::2]
        mask = eligible[patch]
        safe = cv2.erode(mask.astype(np.uint8),np.ones((5,5),np.uint8),
                         borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
        update = np.where(mask,fused[patch]-output[patch],0.)
        low = cv2.sepFilter2D(update,-1,kernel,kernel,borderType=cv2.BORDER_CONSTANT)
        output[patch] += safe*(confidence[0]*low+confidence[1]*(update-low))
        band_totals += confidence*safe.sum()
    return output, {name:float(total/ref.size) for name,total in zip(("low","high"),band_totals)}
