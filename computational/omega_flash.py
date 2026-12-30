"""Offline blend of calibrated aligned ambient and flash renderings."""
import cv2
import numpy as np


def blend_flash(ambient, flash, *, strength, static, white, flash_gain=(1.,1.,1.)):
    """Local blend in linear RGB using caller-verified static correspondences.

    Strength is a per-pixel artistic mask. Gains map the flash rendition into
    the ambient linear RGB space. Clipping, motion and uncertain boundaries
    retain the ambient frame.
    """
    a,b = np.asarray(ambient,float),np.asarray(flash,float)
    weight = np.asarray(strength,float)
    gain = np.asarray(flash_gain,float)
    if (a.shape!=b.shape or a.ndim!=3 or a.shape[-1]!=3 or min(a.shape[:2])<5
            or not np.isfinite(white) or white<=0
            or not all(np.isfinite(x).all() for x in (a,b,weight,gain))
            or min(a.min(),b.min())<0 or max(a.max(),b.max())>white
            or weight.shape!=a.shape[:2] or weight.min()<0 or weight.max()>1
            or static.shape!=weight.shape or static.dtype!=bool
            or gain.shape!=(3,) or np.any((gain<.25)|(gain>4))):
        raise ValueError("Expected calibrated, aligned RGB and compatible masks")
    calibrated = b*gain
    safe = static & (a.max(axis=-1)<white)&(b.max(axis=-1)<white)
    safe &= calibrated.max(axis=-1)<white
    safe = cv2.erode(safe.astype(np.uint8),np.ones((5,5),np.uint8),
                     borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
    weights = np.where(safe,weight,0.)
    return a+(calibrated-a)*weights[...,None],weights
