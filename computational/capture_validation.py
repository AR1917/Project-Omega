"""Opt-in local capture evidence. No automatic image modification or approval."""
import argparse
import json
import os
import tempfile
from pathlib import Path
import numpy as np
import fidelity
import precision_raw as p
import capture_review as c
import integrated_quality as iq
import optical_benchmark as ob


def intake(root, paths, backend=None, metadata_runner=None):
    """Build existing fixture schema from explicitly selected local RAWs; decode to confirm dimensions."""
    root=Path(root).resolve(strict=True); entries=[]; seen=set()
    for path in paths:
        src=(root/path).resolve(strict=True)
        if not src.is_relative_to(root) or src.suffix.lower()!='.arw': raise ValueError('Local ARW required')
        meta=fidelity.capture_metadata(src, **({'runner':metadata_runner} if metadata_runner is not None else {}))
        if meta['sha256'] in seen: raise ValueError('Duplicate RAW')
        a,r=p.develop_record(src,backend=backend)
        if r['source_sha256']!=meta['sha256'] or a.dtype!=np.uint16 or a.ndim!=3 or a.shape[2]!=3: raise ValueError('Invalid RAW development')
        seen.add(meta['sha256']); entries.append(dict(path=str(src.relative_to(root)),sha256=meta['sha256'],shape=list(a.shape)))
    if not entries: raise ValueError('No fixtures')
    return dict(schema=1,fixtures=entries,backend_injected=backend is not None or metadata_runner is not None)


def geometry_motion(delta, interval, exposure, preview_shape, native_shape, native_roi, uncertainty=0):
    """Explicit preview-to-native ROI geometry, no inference of camera crop or stabilization."""
    ph,pw=preview_shape; nh,nw=native_shape; x,y,w,h=native_roi
    if any(type(v)!=int or not 0<v<=2147483647 for v in (ph,pw,nh,nw,w,h)) or any(type(v)!=int or v<0 for v in (x,y)) or x+w>nw or y+h>nh: raise ValueError('Invalid geometry')
    dx,dy=delta
    if not np.isfinite([dx,dy,interval,exposure,uncertainty]).all() or min(interval,exposure)<=0 or uncertainty<0 or abs(dx)>pw or abs(dy)>ph or uncertainty>np.hypot(pw,ph): raise ValueError('Invalid motion')
    sx,sy=w/pw,h/ph; factor=exposure/interval
    with np.errstate(over='ignore',invalid='ignore'):
        estimate=float(np.hypot(dx*sx,dy*sy)*factor)
        upper=estimate+uncertainty*max(sx,sy)*factor
    if not np.isfinite([estimate,upper]).all(): raise ValueError('Motion overflow')
    return dict(estimated_pixels=estimate,upper_pixels=upper,scale=[sx,sy],automatic_control=False,assumption='caller-verified ROI, no rotation, constant velocity')


def focus_repeatability(frames, shot, read_variance, grid=3):
    """Matched static target and identical exposure required; no ranking across scenes."""
    frames=[p._linear(a) for a in frames]
    if not 3<=len(frames)<=16 or len({a.shape for a in frames})!=1 or len({p.array_hash(a) for a in frames})!=len(frames): raise ValueError('Distinct matched captures required')
    scores=np.array([[r['detail_energy'] for r in c.focus_regions(a,shot,read_variance,grid)] for a in frames]); med=np.median(scores,axis=0)
    return dict(regions=[dict(row=i//grid,column=i%grid,median=float(m),relative_mad=float(np.median(np.abs(scores[:,i]-m))/m) if m>0 else None) for i,m in enumerate(med)],frames=len(frames),automatic_selection=False)


def lens_evidence(paths, identity, slope, intercept):
    """Repeat slanted-edge measurements, bound to exact supplied linear patch files."""
    if set(identity)!={'camera','lens','focal_mm','aperture','region'} or identity['camera']!='ILCE-7M2' or not identity['lens'] or not identity['region'] or not np.isfinite([identity['focal_mm'],identity['aperture']]).all() or min(identity['focal_mm'],identity['aperture'])<=0: raise ValueError('Invalid lens identity')
    paths=list(paths); hashes=[fidelity.digest(f) for f in paths]
    if not 3<=len(paths)<=16 or len(set(hashes))!=len(hashes): raise ValueError('Distinct repeated patches required')
    values=[]
    for f in paths:
        a=np.load(f,allow_pickle=False)
        if a.ndim!=2 or a.size>1024**2 or not np.isfinite(a).all() or a.min()<=0 or a.max()>=1: raise ValueError('Unclipped linear patch required')
        v=ob.mtf50(a,slope,intercept)
        if v is None: raise ValueError('MTF50 not resolved below Nyquist')
        values.append(v)
    if hashes!=[fidelity.digest(f) for f in paths]: raise IOError('Evidence changed')
    return dict(identity=dict(identity),patch_sha256=hashes,slope=slope,intercept=intercept,mtf50_cycles_per_pixel=values,median=float(np.median(values)),range=float(np.ptp(values)),automatic_correction=False)


def end_to_end(manifest, output, backend=None, metadata_runner=None):
    """Run existing fixture validation then reopen each bundle and replay both RAW developments."""
    manifest=Path(manifest); before=fidelity.digest(manifest); spec=json.loads(manifest.read_text()); root=manifest.parent.resolve()
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        result=iq.validate_fixtures(manifest,scratch,backend,metadata_runner)
        for entry, item in zip(spec['fixtures'],result['fixtures'],strict=True):
            src=(root/entry['path']).resolve()
            with iq.mapped_bundle(item['bundle']) as (_,__,report):
                prov=report['provenance']
                item['replays']=[c.replay(src,prov[k],backend) for k in ('reference_development','candidate_development')]
            if fidelity.digest(src)!=entry['sha256']: raise IOError('Source changed')
        if fidelity.digest(manifest)!=before: raise IOError('Manifest changed')
        published=[]
        try:
            for item in result['fixtures']:
                src=Path(item['bundle']); dest=output/src.name
                os.link(src,dest); published.append(dest); item['bundle']=str(dest)
        except Exception:
            for dest in published: dest.unlink()
            raise
    return dict(result,manifest_sha256=before,validation='development reproducibility only',automatic_approval=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__); sub=cli.add_subparsers(dest='command',required=True)
    a=sub.add_parser('intake');a.add_argument('root');a.add_argument('paths',nargs='+')
    b=sub.add_parser('validate');b.add_argument('manifest');b.add_argument('output');b.add_argument('--approve-experimental',action='store_true')
    args=cli.parse_args()
    if args.command=='intake': result=intake(args.root,args.paths)
    else:
        if not args.approve_experimental:cli.error('Explicit experimental approval required')
        result=end_to_end(args.manifest,args.output)
    print(json.dumps(result,indent=2,allow_nan=False))
