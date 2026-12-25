"""Read-only capture session and optical evidence; never certifies hardware automatically."""
from pathlib import Path
import json
import numpy as np
import fidelity
import optical_validation as optical


def session(root, paths, scene_id, runner=None):
    root=Path(root).resolve(strict=True)
    paths=list(paths)
    if not isinstance(scene_id,str) or not scene_id.strip() or not 3<=len(paths)<=16: raise ValueError('Scene attestation and 3–16 captures required')
    rows=[]
    for path in paths:
        p=(root/path).resolve(strict=True)
        if not p.is_relative_to(root): raise ValueError('Outside fixture root')
        m=fidelity.capture_metadata(p, **({'runner':runner} if runner is not None else {}))
        rows.append(dict(m,path=str(p.relative_to(root))))
    keys=('camera','lens','focal_mm','aperture','seconds','iso')
    if len({tuple(r[k] for k in keys) for r in rows})!=1: raise ValueError('Capture settings mismatch')
    if len({r['sha256'] for r in rows})!=len(rows): raise ValueError('Duplicate captures')
    if any(fidelity.digest(root/r['path'])!=r['sha256'] for r in rows): raise IOError('Capture changed')
    return dict(scene_attestation=scene_id,captures=rows,backend_injected=runner is not None,scene_verified=False)


def regional_alignment(reference,candidate,patch=96):
    a,b=map(np.asarray,(reference,candidate))
    if a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or type(patch)!=int or not 32<=patch<=1024 or min(a.shape[:2])<3*patch: raise ValueError('Five disjoint native patches required')
    h,w=a.shape[:2]; positions=[(0,0),(w-patch,0),(0,h-patch),(w-patch,h-patch),((w-patch)//2,(h-patch)//2)]
    results=[]
    for x,y in positions:
        try: r=optical.alignment(a[y:y+patch,x:x+patch],b[y:y+patch,x:x+patch])
        except ValueError as e: r=dict(passed=False,reason=str(e))
        results.append(dict(x=x,y=y,**r))
    return dict(regions=results,passed=all(r['passed'] for r in results),resampled=False)


def optical_uncertainty(paths,record):
    optical.replay_lens(paths,record)
    a=np.asarray(record['mtf50_cycles_per_pixel'],dtype=float)
    # Descriptive repeatability only: no normality or independent sampling assumption.
    return dict(n=len(a),median=float(np.median(a)),sample_sd=float(a.std(ddof=1)),mad=float(np.median(abs(a-np.median(a)))),observed_interval=[float(a.min()),float(a.max())],confidence_interval=None,systematic_uncertainty='unmeasured')


STAGES=('android_build','install_launch','preview_geometry','capture_restore','raw_integrity','uninstall')
def evidence(root, entries):
    """Inventory operator-supplied logs; hashes bind bytes, not truth of assertions."""
    root=Path(root).resolve(strict=True); rows=[]; seen=set()
    for entry in entries:
        stage=entry['stage']; p=(root/entry['path']).resolve(strict=True)
        if stage not in STAGES or stage in seen or not p.is_relative_to(root) or not p.is_file() or not p.stat().st_size or entry['outcome'] not in ('pass','fail','blocked'): raise ValueError('Invalid evidence entry')
        seen.add(stage); rows.append(dict(stage=stage,path=str(p.relative_to(root)),outcome=entry['outcome'],sha256=fidelity.digest(p)))
    if len({r['sha256'] for r in rows})!=len(rows): raise ValueError('Duplicate evidence bytes')
    return dict(entries=rows,missing=[s for s in STAGES if s not in seen],operator_reported=True,hardware_validated=False)
