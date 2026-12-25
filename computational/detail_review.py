"""Native-pixel comparison for RGB16 sRGB. Metrics are diagnostics, not proof of fidelity."""
import numpy as np
import cv2
from editorial import validate, srgb_to_linear


def region(a, x, y, width=384, height=384):
    validate(a)
    if any(not isinstance(v,(int,np.integer)) for v in (x,y,width,height)) or min(x,y)<0 or min(width,height)<1 or x+width>a.shape[1] or y+height>a.shape[0]:
        raise ValueError('Region outside native frame')
    return a[y:y+height,x:x+width]


def compare(base, candidate, tile=256):
    """Bounded-row diagnostics; never automatically approve changed pixels."""
    validate(base);validate(candidate)
    if base.shape!=candidate.shape or not isinstance(tile,int) or tile<1:raise ValueError('Matching native geometry required')
    changed=clipped=dark=0; total=base.shape[0]*base.shape[1]; squared=0.; peak=0
    for y in range(0,len(base),tile):
        a=base[y:y+tile]; b=candidate[y:y+tile]
        d=b.astype(np.int32)-a.astype(np.int32)
        changed+=np.count_nonzero(np.any(d!=0,axis=2))
        clipped+=np.count_nonzero(np.any((b==65535)&(a<65535),axis=2))
        dark+=np.count_nonzero(np.any((b==0)&(a>0),axis=2))
        squared+=np.sum(d.astype(np.float64)**2);peak=max(peak,int(np.max(abs(d))))
    return dict(pixels=total,changed=int(changed),new_highlight_clipped=int(clipped),new_black_clipped=int(dark),rmse=float(np.sqrt(squared/(3*total))),max_delta=peak,automatic_accept=changed==0,blocked=bool(clipped or dark))


def patch_metrics(a):
    """Linear luminance diagnostics for user-selected same-coordinate patches.
    Gradient and residual energy can rise from noise, not just real detail.
    """
    validate(a)
    if min(a.shape[:2])<8:raise ValueError('Patch too small')
    l=srgb_to_linear(a.astype(np.float32)/65535)@np.array([.2126,.7152,.0722],np.float32)
    gx=cv2.Sobel(l,cv2.CV_32F,1,0,ksize=3)/8;gy=cv2.Sobel(l,cv2.CV_32F,0,1,ksize=3)/8
    r=l-cv2.GaussianBlur(l,(5,5),1)
    return dict(gradient_rms=float(np.sqrt(np.mean(gx[2:-2,2:-2]**2+gy[2:-2,2:-2]**2))),residual_rms=float(np.sqrt(np.mean(r[2:-2,2:-2]**2))))
