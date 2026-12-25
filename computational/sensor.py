"""Optional desktop linear RGB calibration; requires measured calibration inputs."""
import numpy as np

def calibrate(image, dark=None, flat=None, bad=None):
    a=np.asarray(image,dtype=np.float32).copy()
    if a.ndim!=3 or a.shape[-1]!=3 or not np.isfinite(a).all(): raise ValueError('Expected finite RGB')
    def frame(x):
        x=np.asarray(x,dtype=np.float32)
        if x.shape!=a.shape or not np.isfinite(x).all(): raise ValueError('Invalid calibration frame')
        return x
    if dark is not None: a-=frame(dark)
    if flat is not None:
        f=frame(flat)
        if np.any(f<=0): raise ValueError('Flat must be positive and dark-corrected')
        a*=np.median(f,axis=(0,1))/f
    if bad is not None:
        mask=np.asarray(bad,dtype=bool)
        if mask.shape!=a.shape[:2]: raise ValueError('Invalid bad pixel mask')
        original=a.copy()
        for y,x in np.argwhere(mask):
            ys=slice(max(0,y-1),y+2); xs=slice(max(0,x-1),x+2)
            neighbors=original[ys,xs][~mask[ys,xs]]
            if not len(neighbors): raise ValueError('No valid neighbors')
            a[y,x]=np.median(neighbors,axis=0)
    return a

def color_matrix(image,matrix):
    a=np.asarray(image,dtype=np.float32); m=np.asarray(matrix,dtype=np.float32)
    if a.ndim!=3 or a.shape[-1]!=3 or m.shape!=(3,3) or not np.isfinite(a).all() or not np.isfinite(m).all(): raise ValueError('Invalid color transform')
    return a@m.T
