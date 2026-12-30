"""Read-only focus diagnostics on linear luminance patches."""
import cv2
import numpy as np


def focus_peaking(luma, *, noise_dn, white, threshold=6.):
    """Return an edge overlay and a noise-adjusted patch sharpness score."""
    image = np.asarray(luma,float)
    if (image.ndim!=2 or min(image.shape)<12 or not np.isfinite(image).all()
            or not 0<noise_dn<white<=65535 or not np.isfinite(threshold) or threshold<4
            or image.min()<0 or image.max()>white):
        raise ValueError("Expected calibrated linear luminance")
    # Central differences at two separations reject one-pixel impulses.
    fine = np.hypot((image[2:,1:-1]-image[:-2,1:-1])/2,
                    (image[1:-1,2:]-image[1:-1,:-2])/2)
    coarse_image = cv2.GaussianBlur(image,(5,5),1.)
    coarse = np.hypot((coarse_image[2:,1:-1]-coarse_image[:-2,1:-1])/2,
                      (coarse_image[1:-1,2:]-coarse_image[1:-1,:-2])/2)
    valid = cv2.erode(((image>noise_dn)&(image<white)).astype(np.uint8),
                      np.ones((7,7),np.uint8),
                      borderType=cv2.BORDER_CONSTANT,borderValue=0)[1:-1,1:-1].astype(bool)
    above = (fine>threshold*noise_dn)&(coarse>threshold*noise_dn/2)&valid
    overlay = np.zeros(image.shape,bool)
    overlay[1:-1,1:-1] = above
    score = float(np.sqrt(np.mean(np.where(above,np.maximum(fine**2-noise_dn**2,0),0))))
    return overlay,score


def native_loupe(image, *, center_yx, size=64, zoom=2):
    """Return the exact input crop and a nearest-neighbor integer display view."""
    a = np.asarray(image)
    if (a.ndim not in (2,3) or type(size) is not int or not 8<=size<=512
            or type(zoom) is not int or not 1<=zoom<=8
            or len(center_yx)!=2 or any(type(v) is not int for v in center_yx)):
        raise ValueError("Invalid loupe coordinates or zoom")
    h,w = a.shape[:2]
    y,x = center_yx
    if not (0<=y<h and 0<=x<w):
        raise ValueError("Center outside source")
    top = max(0,min(h-size,y-size//2))
    left = max(0,min(w-size,x-size//2))
    crop = a[top:top+size,left:left+size].copy()
    return crop,np.repeat(np.repeat(crop,zoom,axis=0),zoom,axis=1),(top,left)
