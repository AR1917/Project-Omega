"""Offline point-source qualification for already aligned sky patches."""
import cv2
import numpy as np


def repeated_stars(frames, *, noise_dn, white, sky, defects=None, threshold=6.):
    """Find repeatable sky peaks and report local second-moment PSF widths.

    Frames share geometry and exposure. Known detector defects must be mapped
    into the same coordinates. The caller supplies a sky mask.
    """
    a = np.asarray(frames)
    if (a.ndim!=3 or len(a)<3 or min(a.shape[1:])<9 or a.dtype!=np.uint16
            or not 0<noise_dn<white<=65535 or not np.isfinite(threshold) or threshold<3
            or sky.shape!=a.shape[1:] or sky.dtype!=bool):
        raise ValueError("Invalid matched star observations")
    if defects is None:
        defects = np.zeros_like(sky)
    if defects.shape!=sky.shape or defects.dtype!=bool:
        raise ValueError("Expected calibrated defect mask")
    median = np.median(a,axis=0)
    background = cv2.medianBlur(median.astype(np.float32),5)
    signal = (a-background)>(threshold*noise_dn)
    repeat = signal.sum(axis=0)>=max(3,len(a)-1)
    valid = sky & ~defects & (a<white).all(axis=0)
    neighborhood = np.ones((5,5),np.uint8)
    safe = cv2.erode(valid.astype(np.uint8),neighborhood,borderType=cv2.BORDER_CONSTANT,borderValue=0)>0
    peaks = repeat & safe & (median==cv2.dilate(median,neighborhood))
    result = []
    yy,xx = np.mgrid[-2:3,-2:3]
    for y,x in zip(*np.nonzero(peaks)):
        patch = np.maximum(median[y-2:y+3,x-2:x+3]-background[y,x]-noise_dn,0)
        total = patch.sum()
        cy,cx = (patch*yy).sum()/total,(patch*xx).sum()/total
        width = np.sqrt((patch*((yy-cy)**2+(xx-cx)**2)).sum()/(2*total))
        if width<.4:
            continue
        result.append(dict(y=float(y+cy),x=float(x+cx),rms_width_px=float(width),
                           peak_snr=float((median[y,x]-background[y,x])/noise_dn)))
    return result
