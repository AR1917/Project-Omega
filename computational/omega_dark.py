"""Dark-frame banding measurements with separate fit and validation captures."""
import numpy as np


def _validate(frames):
    a = np.asarray(frames)
    if a.ndim!=3 or a.dtype!=np.uint16 or len(a)<3 or min(a.shape[1:])<8:
        raise ValueError("Need three or more matched uint16 dark frames")
    return a


def fit_banding(darks, holdout, *, white=16383):
    """Estimate fixed row offsets for each Bayer phase and score held-out darks.

    The caller supplies dark frames at the same ISO and temperature. No scene
    images are used to estimate offsets.
    """
    darks, holdout = _validate(darks), _validate(holdout)
    if (darks.shape[1:]!=holdout.shape[1:] or not 0<white<=65535
            or darks.max()>=white or holdout.max()>=white):
        raise ValueError("Incompatible or clipped darks")
    # Hashless duplicate check on this small calibration set.
    if any(np.array_equal(a,b) for a in darks for b in holdout):
        raise ValueError("Validation darks must be independent of training")
    rows = []
    report = []
    for y,x in np.ndindex(2,2):
        training = np.median(darks[:,y::2,x::2],axis=(0,2))
        offset = training-np.median(training)
        samples = np.median(holdout[:,y::2,x::2],axis=2)
        centered = samples-np.median(samples,axis=1,keepdims=True)
        corrected = centered-offset
        corrected -= np.median(corrected,axis=1,keepdims=True)
        before = float(np.sqrt(np.mean(centered**2)))
        after = float(np.sqrt(np.mean(corrected**2)))
        rows.append(offset)
        report.append(dict(phase_yx=[y,x],before_dn=before,after_dn=after,qualified=after<before))
    return rows,report


def apply_banding(mosaic, profile, report, *, white=16383):
    """Apply an explicitly selected trained profile, preserving clipped samples."""
    if mosaic.ndim!=2 or mosaic.dtype!=np.uint16 or not 0<white<=65535:
        raise ValueError("Expected a uint16 mosaic and a valid white level")
    if len(profile)!=4 or len(report)!=4 or not all(row["qualified"] for row in report):
        raise ValueError("Every Bayer phase must improve on held-out darks")
    output = mosaic.copy()
    for i,(y,x) in enumerate(np.ndindex(2,2)):
        view = output[y::2,x::2]
        offsets = np.asarray(profile[i],float)
        if offsets.shape!=(len(view),) or not np.isfinite(offsets).all():
            raise ValueError("Profile dimensions differ")
        mask = view<white
        corrected = np.clip(np.rint(view-offsets[:,None]),0,white-1)
        view[mask] = corrected[mask].astype(np.uint16)
    return output
