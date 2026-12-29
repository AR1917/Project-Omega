"""Opt-in equal-exposure linear RGB stack evaluation; no camera or RAW writes."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import tempfile
import cv2
import numpy as np
from reconstruction import translation

@dataclass(frozen=True)
class Capture:
    camera: str
    lens: str
    focal_mm: float
    aperture: float
    seconds: float
    iso: int
    encoding: str
    focus_id: str


def validate(frames, metadata):
    if not 2 <= len(frames) <= 8 or len(frames)!=len(metadata):
        raise ValueError('Need 2–8 frames and matching metadata')
    m=metadata[0]
    if not isinstance(m,Capture) or m.camera!='ILCE-7M2' or not all(isinstance(s,str) and s.strip() for s in (m.lens,m.focus_id)) or m.encoding not in ('linear-sRGB','linear-AdobeRGB'):
        raise ValueError('Explicit compatible capture metadata required')
    if not np.isfinite([m.focal_mm,m.aperture,m.seconds,m.iso]).all() or min(m.focal_mm,m.aperture,m.seconds,m.iso)<=0:
        raise ValueError('Invalid exposure metadata')
    if any(x!=m for x in metadata): raise ValueError('Capture settings differ')
    a=[np.asarray(f) for f in frames]
    if any(f.dtype!=np.float32 or f.shape!=a[0].shape or f.ndim!=3 or f.shape[-1]!=3 or min(f.shape[:2])<16 or not np.isfinite(f).all() or f.min()<0 or f.max()>1 for f in a):
        raise ValueError('Matching normalized float32 linear RGB required')
    return a


def sharpness_score(a,shot,read):
    """Noise-adjusted horizontal/vertical first-difference energy, not MTF."""
    if not np.isfinite([shot,read]).all() or min(shot,read)<0: raise ValueError('Invalid noise model')
    # Per-channel variance model, assuming independent noise; correlated demosaic noise is a limitation.
    v=shot*a+read
    scores=[]
    for axis in (0,1):
        x,y=(a[1:],a[:-1]) if axis==0 else (a[:,1:],a[:,:-1])
        u,w=(v[1:],v[:-1]) if axis==0 else (v[:,1:],v[:,:-1])
        ok=(x>.02)&(x<.95)&(y>.02)&(y<.95)
        if ok.sum()<.1*ok.size: raise ValueError('Insufficient usable detail samples')
        scores.append(float(np.mean(((x-y)**2-u-w)[ok],dtype=np.float64)))
    return max(0.,sum(scores)/2)


def align_mask(ref,frame,shot,read):
    (dx,dy),c=translation(ref,frame)
    (rx,ry),rc=translation(frame,ref)
    if np.hypot(dx+rx,dy+ry)>.35: raise ValueError('Inconsistent registration')
    h,w=ref.shape[:2]; m=np.float32([[1,0,dx],[0,1,dy]])
    a=cv2.warpAffine(frame,m,(w,h),flags=cv2.INTER_LINEAR)
    valid=cv2.warpAffine(np.ones((h,w),np.float32),m,(w,h),flags=cv2.INTER_LINEAR)>.9999
    # Conservative noise tolerance plus hard cap; protect clipped and near-black pixels.
    tol=np.minimum(.035,np.maximum(.004,4*np.sqrt(shot*(a+ref)+2*read)))
    ok=valid & np.all((abs(a-ref)<=tol)&(ref>.02)&(ref<.95)&(a>.02)&(a<.95),axis=2)
    ok=cv2.erode(ok.astype(np.uint8),np.ones((5,5),np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
    if ok.mean()<.5: raise ValueError('Insufficient static overlap')
    return a,ok,min(c,rc)


def evaluate(frames,metadata,shot,read):
    a=validate(frames,metadata)
    scores=[sharpness_score(f,shot,read) for f in a]; i=int(np.argmax(scores)); ref=a[i].copy()
    total=ref.copy(); weight=np.ones(ref.shape[:2],np.float32); rejected={}; rejection_codes={}; accepted=[i]
    for j,f in enumerate(a):
        if j==i: continue
        if any(np.array_equal(f,a[k]) for k in accepted):
            rejected[j] = 'Pixel-identical frame'
            rejection_codes[j] = 'duplicate_frame'
            continue
        try: aligned,ok,c=align_mask(ref,f,shot,read)
        except (ValueError, cv2.error) as e:
            rejected[j] = str(e)
            rejection_codes[j] = 'registration_failed'
            continue
        total+=aligned*(ok*c)[...,None]; weight+=ok*c; accepted.append(j)
    candidate=total/weight[...,None]; candidate[weight==1]=ref[weight==1]
    return ref,candidate,weight,dict(reference=i,scores=scores,accepted=accepted,rejected=rejected,
                                           rejection_schema=1,rejection_codes=rejection_codes,encoding=metadata[0].encoding)


def compare(ref,candidate,support):
    if ref.shape!=candidate.shape or support.shape!=ref.shape[:2] or not all(np.isfinite(x).all() for x in (ref,candidate,support)) or np.any(support<1) or np.any((candidate<0)|(candidate>1)):
        raise ValueError('Invalid comparison')
    changed=np.any(ref!=candidate,axis=2)
    clipping=np.any(((candidate==1)&(ref<1))|((candidate==0)&(ref>0)),axis=2)
    unsupported=changed&(support==1)
    # Diagnostic only: a lower gradient may mean noise reduction or lost detail.
    def energy(x): return float(np.mean(np.diff(x,axis=1)**2,dtype=np.float64)+np.mean(np.diff(x,axis=0)**2,dtype=np.float64))
    return dict(changed=int(changed.sum()),unsupported_changes=int(unsupported.sum()),new_clipping=int(clipping.sum()),supported_fraction=float(np.mean(support>1)),reference_energy=energy(ref),candidate_energy=energy(candidate),blocked=bool(clipping.any() or unsupported.any()))


def export_review(path,ref,candidate,support,report,*,approve=False):
    """Verified separate NPZ evaluation bundle; not a display-ready master."""
    path=Path(path)
    if path.suffix.lower()!='.npz' or path.exists(): raise ValueError('New NPZ destination required')
    metrics=compare(ref,candidate,support)
    if metrics['blocked'] or (metrics['changed'] and not approve): raise ValueError('Quality gate or explicit approval required')
    payload=json.dumps(dict(report=report,metrics=metrics),sort_keys=True)
    fd,tmp=tempfile.mkstemp(suffix='.npz',dir=path.parent); os.close(fd)
    try:
        np.savez(tmp,reference=ref,candidate=candidate,support=support,report=payload)
        with np.load(tmp,allow_pickle=False) as z:
            if not all(np.array_equal(z[k],v) for k,v in [('reference',ref),('candidate',candidate),('support',support)]) or str(z['report'])!=payload: raise IOError('Review verification failed')
        os.link(tmp,path)
    finally: os.unlink(tmp)
    return path
