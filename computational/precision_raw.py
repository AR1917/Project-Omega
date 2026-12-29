"""Opt-in RAW evidence and review tools. No automatic image enhancement or approval."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import numpy as np
import fidelity
import raw_quality


def array_hash(a):
    a=np.asarray(a)
    h=hashlib.sha256(json.dumps([a.dtype.str,a.shape]).encode())
    for y in range(0,len(a),128): h.update(np.ascontiguousarray(a[y:y+128]).tobytes())
    return h.hexdigest()


def develop_record(source, algorithm='AHD', highlight='Clip', space='sRGB', backend=None):
    """Record requested options and exact output; backend defaults remain backend-dependent."""
    before=fidelity.digest(source)
    if backend is None:
        import rawpy as backend
    a=raw_quality.develop(source,algorithm,highlight,space,backend)
    if fidelity.digest(source)!=before: raise IOError('RAW changed during development')
    return a,dict(schema=1,source_sha256=before,output_sha256=array_hash(a),shape=list(a.shape),dtype=a.dtype.str,algorithm=algorithm,highlight=highlight,space=space,gamma=[1,1],no_auto_bright=True,use_camera_wb=True,output_bps=16,backend_version=str(getattr(backend,'__version__','unknown')),libraw_version=str(getattr(backend,'libraw_version','unknown')))


def _linear(a):
    a=np.asarray(a)
    if a.dtype!=np.float32 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16: raise ValueError('Expected normalized float32 linear RGB')
    for y in range(0,len(a),64):
        r=a[y:y+64]
        if not np.isfinite(r).all() or r.min()<0 or r.max()>1: raise ValueError('Expected normalized float32 linear RGB')
    return a


def calibrate_channels(pairs):
    """Fit per-channel developed-RGB variance; pairs must be matched uniform flats."""
    pairs=[(_linear(a),_linear(b)) for a,b in pairs]
    if len(pairs)<3: raise ValueError('Three or more flat pairs required')
    hashes=[]
    for a,b in pairs:
        if a.shape!=b.shape: raise ValueError('Flat shape mismatch')
        hashes.extend([array_hash(a),array_hash(b)])
    if len(set(hashes))!=len(hashes): raise ValueError('Duplicate calibration frames')
    return [raw_quality.fit_noise([(a[...,c],b[...,c]) for a,b in pairs]) for c in range(3)]


def calibration_evidence(paths, identity):
    """Bind calibration to actual NPY flat files and recompute coefficients, not just a declared hash."""
    keys=('camera','lens','focal_mm','aperture','iso','encoding','development_id')
    if set(identity)!=set(keys) or identity['camera']!='ILCE-7M2' or identity['encoding'] not in ('linear-sRGB','linear-AdobeRGB') or not isinstance(identity['development_id'],str) or not identity['development_id']: raise ValueError('Explicit calibration identity required')
    paths=[(Path(a),Path(b)) for a,b in paths]
    hashes=[[fidelity.digest(a),fidelity.digest(b)] for a,b in paths]
    pairs=[(np.load(a,allow_pickle=False,mmap_mode='r'),np.load(b,allow_pickle=False,mmap_mode='r')) for a,b in paths]
    fits=calibrate_channels(pairs)
    if hashes!=[[fidelity.digest(a),fidelity.digest(b)] for a,b in paths]: raise IOError('Calibration inputs changed')
    return dict(schema=1,identity=dict(identity),units='normalized-linear-rgb-variance',flat_file_hashes=hashes,channels=[dict(shot=f['shot'],read_variance=f['read']**2,fit_rmse=f['fit_rmse'],levels=f['levels']) for f in fits])


def verify_calibration(record, paths, identity):
    fresh=calibration_evidence(paths,identity)
    if fresh!=record: raise ValueError('Calibration evidence mismatch')
    return fresh


def edge_review(reference,candidate,edge_threshold=.04,overshoot_tolerance=.005):
    """Matched local extrema and gradient reversals, not proof of optical resolution."""
    a,b=_linear(reference),_linear(candidate)
    if a.shape!=b.shape or not 0<edge_threshold<1 or not 0<=overshoot_tolerance<1: raise ValueError('Invalid edge review')
    new_high=new_low=overshoot=reversals=edges=0
    for y in range(1,len(a)-1,128):
        end=min(y+128,len(a)-1); r=a[y:end,1:-1]; c=b[y:end,1:-1]
        neighbors=[r,a[y-1:end-1,1:-1],a[y+1:end+1,1:-1],a[y:end,:-2],a[y:end,2:]]
        lo=np.minimum.reduce(neighbors); hi=np.maximum.reduce(neighbors); edge=hi-lo>=edge_threshold
        edges+=int(edge.sum()); overshoot+=int((edge&((c>hi+overshoot_tolerance)|(c<lo-overshoot_tolerance))).sum())
    for y in range(0,len(a),128):
        r=a[y:y+128]; c=b[y:y+128]
        new_high+=int(((r<1)&(c==1)).sum()); new_low+=int(((r>0)&(c==0)).sum())
        dr=np.diff(r,axis=1); dc=np.diff(c,axis=1)
        reversals+=int(((np.abs(dr)>=edge_threshold)&(dr*dc<0)).sum())
    return dict(new_highlight_samples=new_high,new_shadow_samples=new_low,edge_samples=edges,local_overshoot_samples=overshoot,horizontal_gradient_reversals=reversals,automatic_approval=False)


def review_bundle(dest,reference,candidate,provenance):
    """Lossless numerical review package; no display-ready master or automatic approval."""
    a,b=_linear(reference),_linear(candidate); p=Path(dest)
    if p.suffix.lower()!='.npz' or p.exists(): raise ValueError('New NPZ required')
    report=dict(schema=1,reference_sha256=array_hash(a),candidate_sha256=array_hash(b),provenance=provenance,diagnostics=edge_review(a,b),experimental=True,automatic_approval=False)
    meta=json.dumps(report,allow_nan=False,sort_keys=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,suffix='.npz'); os.close(fd)
    try:
        np.savez(tmp,reference=a,candidate=b,report=meta)
        with np.load(tmp,allow_pickle=False) as z:
            if array_hash(z['reference'])!=report['reference_sha256'] or array_hash(z['candidate'])!=report['candidate_sha256'] or str(z['report'])!=meta: raise IOError('Review package verification failed')
        os.link(tmp,p)
    finally: os.unlink(tmp)
    return report


def shadow_precision(samples):
    """Compare float32 and float64 means with an exact uint16 accumulator."""
    a = np.asarray(samples)
    if a.ndim < 2 or a.dtype != np.uint16 or a.shape[0] < 2 or a.max() > 64:
        raise ValueError("Expected a shadow burst in 0–64 DN")
    exact = a.sum(axis=0, dtype=np.uint64)/len(a)
    return {name: float(np.max(np.abs(a.mean(axis=0, dtype=dtype)-exact)))
            for name, dtype in (("float32_max_dn", np.float32), ("float64_max_dn", np.float64))}
