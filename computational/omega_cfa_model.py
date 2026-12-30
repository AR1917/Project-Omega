"""Patch-scale CFA observation operator on a piecewise constant linear RGB grid."""
import cv2
import numpy as np


def area_observer(shape, sensor_shape, *, scale=2., origin_yx=(0,0),
                  reference_origin_yx=(0,0), shift_yx=(0.,0.), pattern="RGGB", psf=None):
    """Return forward, transpose and support.

    Origins are absolute sensor coordinates. The shift maps source sensor
    centers into reference coordinates. Latent cells span 1/scale sensor pixels.
    The optional normalized PSF operates on the latent grid before integration.
    """
    h,w = shape
    rows,cols = sensor_shape
    if (min(h,w,rows,cols)<1 or max(h,w,rows,cols)>1024
            or not np.isfinite(scale) or not 1<=scale<=2
            or pattern not in ("RGGB","BGGR","GRBG","GBRG")
            or any(len(v)!=2 for v in (origin_yx,reference_origin_yx,shift_yx))
            or any(not isinstance(v,(int,np.integer)) for v in (*origin_yx,*reference_origin_yx))
            or not np.isfinite(shift_yx).all()):
        raise ValueError("Invalid patch geometry")
    if psf is not None:
        psf = np.asarray(psf,dtype=float)
        if (psf.ndim!=2 or not all(n%2 and n<=31 for n in psf.shape)
                or not np.isfinite(psf).all() or psf.min()<0 or psf.sum()<=0):
            raise ValueError("Expected a finite nonnegative odd-sized PSF")
        psf = psf/psf.sum()

    def axis(count, axis_id):
        origin = origin_yx[axis_id]-reference_origin_yx[axis_id]
        offset = (np.arange(count)+origin+shift_yx[axis_id])*scale
        floor = np.floor(offset).astype(int)
        indices = floor[None]+np.arange(3)[:,None]
        weights = np.maximum(0,np.minimum(offset[None]+scale,indices+1)-np.maximum(offset[None],indices))/scale
        return indices, weights

    yi, yw = axis(rows, 0)
    xi, xw = axis(cols, 1)
    py,px = (0,0) if psf is None else tuple(s//2 for s in psf.shape)
    vy = (((yi>=py)&(yi<h-py))|(yw==0)).all(axis=0)
    vx = (((xi>=px)&(xi<w-px))|(xw==0)).all(axis=0)
    valid = vy[:,None]&vx[None,:]
    sy,sx = np.nonzero(valid)
    colors = np.array(["RGB".index(c) for c in pattern]).reshape(2,2)
    channels = colors[(sy+origin_yx[0])%2,(sx+origin_yx[1])%2]
    indices = (yi[:,None,sy].clip(0,h-1)*w+xi[None,:,sx].clip(0,w-1))*3+channels
    weights = yw[:,None,sy]*xw[None,:,sx]

    def forward(image):
        a = np.asarray(image,dtype=float)
        if a.shape != (h,w,3):
            raise ValueError("Invalid latent RGB shape")
        if psf is not None:
            a = cv2.filter2D(a,-1,psf,borderType=cv2.BORDER_CONSTANT)
        return (a.ravel()[indices]*weights).sum(axis=(0,1))

    def adjoint(samples):
        a = np.asarray(samples,dtype=float)
        if a.shape != (len(sy),):
            raise ValueError("Invalid CFA sample count")
        rgb = np.bincount(indices.ravel(),(a*weights).ravel(),minlength=h*w*3).reshape(h,w,3)
        if psf is not None:
            rgb = cv2.filter2D(rgb,-1,psf[::-1,::-1],borderType=cv2.BORDER_CONSTANT)
        return rgb

    return forward, adjoint, valid


def solve_patch(reference, observations, *, strength=.05, steps=20):
    """Projected weighted least squares with a reference prior.

    Each observation contains (forward, adjoint, samples, reliability).
    Clipped, occluded or otherwise unusable samples must carry zero weight.
    """
    original = np.asarray(reference,dtype=float)
    if (original.ndim!=3 or original.shape[-1]!=3 or not np.isfinite(original).all()
            or original.min()<0 or not np.isfinite(strength) or strength<=0
            or type(steps) is not int or not 1<=steps<=100):
        raise ValueError("Invalid reference or solver settings")
    terms = []
    support = np.zeros_like(original)
    for forward, adjoint, samples, reliability in observations:
        data, weight = np.asarray(samples,float), np.asarray(reliability,float)
        if (data.ndim!=1 or data.shape!=weight.shape or not np.isfinite(weight).all()
                or np.any((weight<0)|(weight>1)) or not np.isfinite(data[weight>0]).all()
                or np.any(data[weight>0]<0)):
            raise ValueError("Invalid samples or reliability weights")
        support += adjoint(weight)
        terms.append((forward,adjoint,np.where(weight>0,data,0),weight))
    if not terms:
        raise ValueError("Supply at least one observation")
    current = original.copy()
    mass = strength+support
    # The positive area operator gives a row-sum upper bound for AᵀWA.
    for _ in range(steps):
        gradient = strength*(current-original)
        for forward, adjoint, data, weight in terms:
            gradient += adjoint(weight*(forward(current)-data))
        current = np.maximum(0,current-gradient/mass)
    return current, support
