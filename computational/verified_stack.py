"""Desktop equal-exposure stack with conservative motion rejection and support reporting."""
import numpy as np
import cv2
from reconstruction import translation, rgb
from stack import sharpness

def fuse(frames,threshold=.035):
    if not 2<=len(frames)<=8 or not 0<threshold<=.1: raise ValueError('Invalid stack settings')
    frames=[rgb(a) for a in frames]; ref=max(frames,key=sharpness); h,w=ref.shape[:2]; total=ref.copy(); support=np.ones((h,w),np.float32); accepted=1
    for a in frames:
        if a is ref: continue
        if a.shape!=ref.shape: raise ValueError('Dimensions differ')
        try: (dx,dy),conf=translation(ref,a)
        except ValueError: continue
        m=np.float32([[1,0,dx],[0,1,dy]]); aligned=cv2.warpAffine(a,m,(w,h),flags=cv2.INTER_LINEAR); valid=cv2.warpAffine(np.ones((h,w),np.uint8),m,(w,h),flags=cv2.INTER_NEAREST).astype(bool)
        diff=np.max(abs(aligned-ref),axis=2); ok=valid & (diff<=threshold); ok=cv2.erode(ok.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
        if ok.mean()<.5: continue
        weight=ok.astype(np.float32)*conf; total+=aligned*weight[...,None]; support+=weight; accepted+=1
    return total/support[...,None],support,accepted
