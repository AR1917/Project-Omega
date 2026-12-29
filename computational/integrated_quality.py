"""Opt-in bounded-memory verification and real-RAW fixture runner. No image approval."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile
import numpy as np
import fidelity
import precision_raw as p
import quality_workflow as q


def streaming_evidence(paths, identity, rows=64):
    # Separate schema: floating point reduction order differs from legacy evidence.
    keys={'camera','lens','focal_mm','aperture','iso','encoding','development_id'}
    if set(identity)!=keys or identity['camera']!='ILCE-7M2' or identity['encoding'] not in ('linear-sRGB','linear-AdobeRGB') or not identity['development_id']: raise ValueError('Invalid calibration identity')
    paths=[(Path(a),Path(b)) for a,b in paths]
    hashes=[[fidelity.digest(a),fidelity.digest(b)] for a,b in paths]
    pairs=((np.load(a,mmap_mode='r',allow_pickle=False),np.load(b,mmap_mode='r',allow_pickle=False)) for a,b in paths)
    fits=q.streaming_calibration(pairs,rows)
    if hashes!=[[fidelity.digest(a),fidelity.digest(b)] for a,b in paths]: raise IOError('Calibration changed')
    return dict(schema=2,identity=dict(identity),units='normalized-linear-rgb-variance',rows=rows,flat_file_hashes=hashes,channels=[dict(shot=f['shot'],read_variance=f['read']**2,fit_rmse=f['fit_rmse'],levels=f['levels']) for f in fits])


def verify_evidence(record,paths,identity):
    if record.get('schema')==1: return p.verify_calibration(record,paths,identity)
    if record.get('schema')!=2: raise ValueError('Unknown calibration schema')
    fresh=streaming_evidence(paths,identity,record['rows'])
    if fresh!=record: raise ValueError('Calibration evidence mismatch')
    return fresh


def verify_development(a,record,source_hash):
    """Reconstruct exact RGB16 samples from the normalized review, in row blocks."""
    import hashlib
    if record.get('schema')!=1 or record.get('source_sha256')!=source_hash or record.get('shape')!=list(a.shape) or record.get('dtype')!=np.dtype('uint16').str or record.get('gamma')!=[1,1] or record.get('output_bps')!=16 or record.get('no_auto_bright') is not True or record.get('use_camera_wb') is not True: raise ValueError('Development record mismatch')
    if record.get('algorithm') not in ('AHD','DCB','VNG','PPG') or record.get('space') not in ('sRGB','Adobe') or record.get('highlight')!='Clip': raise ValueError('Unsupported development record')
    h=hashlib.sha256(json.dumps([np.dtype('uint16').str,a.shape]).encode())
    for y in range(0,len(a),64):
        r=a[y:y+64]; u=np.rint(r*65535).astype(np.uint16)
        if not np.array_equal(u.astype(np.float32)/65535,r): raise ValueError('Not exact normalized RGB16')
        h.update(u.tobytes())
    if h.hexdigest()!=record.get('output_sha256'): raise ValueError('Development output mismatch')


@contextmanager
def mapped_bundle(path,max_bytes=2*1024**3):
    """Extract only expected members to private scratch disk, then map arrays read-only."""
    with tempfile.TemporaryDirectory(prefix='alpha-review-') as d:
        with zipfile.ZipFile(path) as z:
            members=z.infolist(); names=['reference.npy','candidate.npy','report.npy']
            if sorted(x.filename for x in members)!=sorted(names) or sum(x.file_size for x in members)>max_bytes or z.getinfo('report.npy').file_size>4*1024**2: raise ValueError('Unexpected or oversized bundle')
            for name in names:
                with z.open(name) as src, open(Path(d)/name,'wb') as dst: shutil.copyfileobj(src,dst,1024*1024)
        a,b=(np.load(Path(d)/n,mmap_mode='r',allow_pickle=False) for n in names[:2]); r=json.loads(str(np.load(Path(d)/names[2],allow_pickle=False)))
        if r.get('schema')!=1 or r.get('experimental') is not True or r.get('automatic_approval') is not False: raise ValueError('Invalid review policy')
        if p.array_hash(a)!=r['reference_sha256'] or p.array_hash(b)!=r['candidate_sha256'] or p.edge_review(a,b)!=r['diagnostics']: raise ValueError('Bundle integrity mismatch')
        prov=r['provenance']; ext=prov.get('directional_review')
        if ext is not None and q.directional_review(a,b)!=ext: raise ValueError('Directional diagnostics mismatch')
        if any(k in prov for k in ('reference_development','candidate_development','capture')):
            source=prov['capture']['sha256']
            if prov.get('normalization')!='uint16 / 65535': raise ValueError('Unknown normalization')
            for image,key in ((a,'reference_development'),(b,'candidate_development')): verify_development(image,prov[key],source)
            if prov['reference_development']['space']!=prov['candidate_development']['space']: raise ValueError('Color encoding mismatch')
        try: yield a,b,r
        finally:
            for arr in (a,b): arr._mmap.close()


def validate_fixtures(manifest,output_dir,backend=None,metadata_runner=None):
    """Explicit local fixture manifest; no automatic discovery or network access."""
    manifest=Path(manifest); spec=json.loads(manifest.read_text()); root=manifest.parent.resolve(); out=Path(output_dir)
    if spec.get('schema')!=1 or not spec.get('fixtures'): raise ValueError('Nonempty fixture manifest required')
    out.mkdir(parents=True,exist_ok=True); results=[]; seen=set()
    for entry in spec['fixtures']:
        src=(root/entry['path']).resolve()
        if not src.is_relative_to(root) or src.suffix.lower()!='.arw' or fidelity.digest(src)!=entry['sha256'] or entry['sha256'] in seen: raise ValueError('Invalid or duplicate fixture')
        seen.add(entry['sha256']); dest=out/(entry['sha256']+'.npz')
        with tempfile.TemporaryDirectory(dir=out) as scratch:
            staged=Path(scratch)/'review.npz'
            q.raw_review(src,staged,backend=backend,metadata_runner=metadata_runner)
            with mapped_bundle(staged) as (a,b,r):
                if list(a.shape)!=entry['shape'] or r['provenance']['capture']['sha256']!=entry['sha256']: raise ValueError('Fixture expectation mismatch')
                result=dict(source_sha256=entry['sha256'],shape=list(a.shape),diagnostics=r['diagnostics'],bundle=str(dest))
            os.link(staged,dest)
            results.append(result)
    return dict(fixtures=results,backend_injected=backend is not None or metadata_runner is not None,automatic_approval=False)


def preview_region(a,b,x,y,size=256):
    if a.shape!=b.shape or type(size)!=int or not 1<=size<=512 or not 0<=x<a.shape[1] or not 0<=y<a.shape[0]: raise ValueError('Invalid region')
    # Display only: sRGB transfer for linear sRGB; caller must check encoding.
    def render(v):
        r=v[y:y+size,x:x+size]; return np.rint(np.where(r<=.0031308,12.92*r,1.055*r**(1/2.4)-.055)*255).astype(np.uint8)
    return render(a),render(b)


def main():
    cli=argparse.ArgumentParser(description=__doc__); sub=cli.add_subparsers(dest='command',required=True)
    v=sub.add_parser('verify');v.add_argument('bundle'); f=sub.add_parser('fixtures');f.add_argument('manifest');f.add_argument('output');f.add_argument('--approve-experimental',action='store_true');args=cli.parse_args()
    if args.command=='verify':
        with mapped_bundle(args.bundle) as (_,__,r): print(json.dumps(r,indent=2))
    else:
        if not args.approve_experimental:cli.error('Explicit experimental approval required')
        print(json.dumps(validate_fixtures(args.manifest,args.output),indent=2))

if __name__=='__main__':main()


def pareto_quality(reference, candidate, *, tolerance=1e-9):
    """A gain in one image-quality metric cannot compensate for another loss."""
    keys = {"mtf50": 1, "false_chroma_rms_dn": -1, "shadow_snr": 1, "clipped_samples": -1}
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Invalid metric tolerance")
    failures = []
    for key, direction in keys.items():
        a, b = reference.get(key), candidate.get(key)
        if (a is None or b is None or not np.isfinite([a, b]).all()
                or direction*(b-a) < -tolerance):
            failures.append(key)
    return dict(passed=not failures, failed_metrics=failures)
