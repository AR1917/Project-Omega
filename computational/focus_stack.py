"""Offline aligned linear RGB focus fusion; no camera control."""
import numpy as np
import cv2

def fuse(frames, radius=3, *, confidence=None, smooth_depth=False):
    if not frames or not isinstance(radius,int) or not 1<=radius<=15:
        raise ValueError('Invalid frames or radius')
    ref=np.asarray(frames[0],np.float32)
    if ref.ndim!=3 or ref.shape[2]!=3 or min(ref.shape[:2])<3 or not np.isfinite(ref).all():
        raise ValueError('Invalid reference')
    scores=[]; images=[]
    for frame in frames:
        a=np.asarray(frame,np.float32)
        if a.shape!=ref.shape: raise ValueError('Shape mismatch')
        valid=np.isfinite(a).all(axis=2)
        safe=np.where(valid[...,None],a,ref)
        gray=cv2.cvtColor(safe,cv2.COLOR_RGB2GRAY)
        detail=cv2.Laplacian(cv2.GaussianBlur(gray,(3,3),0.6),cv2.CV_32F)
        score=cv2.boxFilter(detail**2,-1,(2*radius+1,)*2)
        score[~valid]=0
        scores.append(score); images.append(safe)
    s=np.stack(scores); peak=s.max(axis=0)
    weights=(s/np.maximum(peak,1e-12))**4
    if confidence is not None:
        confidence = np.asarray(confidence, np.float32)
        if confidence.shape != weights.shape or not np.isfinite(confidence).all() or confidence.min()<0 or confidence.max()>1:
            raise ValueError("Confidence must match the score maps")
        weights *= confidence
    if smooth_depth:
        labels = cv2.medianBlur(weights.argmax(axis=0).astype(np.uint16), 3)
        weights *= labels == np.arange(len(frames))[:, None, None]
    den=weights.sum(axis=0)
    out=np.zeros_like(ref)
    for a,w in zip(images,weights): out+=a*w[...,None]
    return np.divide(out,den[...,None],out=ref.copy(),where=den[...,None]>1e-8)


def align_breathing(reference, source, *, max_scale_change=.04):
    """Estimate a small focus-dependent scale change and its valid overlap."""
    if __package__:
        from .handheld_overlay import estimate_similarity
    else:
        from handheld_overlay import estimate_similarity

    if (reference.shape != source.shape or reference.ndim != 3 or reference.shape[-1] != 3
            or not np.isfinite(reference).all() or not np.isfinite(source).all()
            or not 0 < max_scale_change <= .15):
        raise ValueError("Expected matched finite RGB and a small scale range")

    def preview(image):
        gray = cv2.cvtColor(image.astype(np.float32), cv2.COLOR_RGB2GRAY)
        lo, hi = np.percentile(gray, [1,99])
        return np.clip((gray-lo) * 255/max(hi-lo, 1e-5), 0, 255).astype(np.uint8)

    matrix = estimate_similarity(preview(reference), preview(source))
    scale = float(np.hypot(matrix[0,0], matrix[0,1]))
    if abs(scale-1) > max_scale_change:
        raise ValueError("Scale difference outside focus-breathing tolerance")
    h,w = reference.shape[:2]
    mask = cv2.warpAffine(np.ones((h,w),np.float32), matrix, (w,h)) >= 1.
    aligned = cv2.warpAffine(source, matrix, (w,h))
    return aligned, mask, scale
