"""Experimental RAW comparison and integrity review; never approves an enhancement."""
import argparse
import json
from pathlib import Path
import numpy as np
import precision_raw as p
import fidelity
import raw_quality


def streaming_calibration(pairs, rows=64):
    """Fit RGB flat-pair noise with row-bounded float64 temporaries and merged variance."""
    if type(rows) is not int or not 1<=rows<=512: raise ValueError('Invalid row limit')
    levels=[]; variances=[]; seen=set()
    for a,b in pairs:
        if a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or a.dtype!=np.float32 or b.dtype!=np.float32: raise ValueError('Invalid flat shape or dtype')
        for x in (a,b):
            h=p.array_hash(x)
            if h in seen: raise ValueError('Duplicate flat')
            seen.add(h)
        n=0; mean=np.zeros(3); m2=np.zeros(3); sa=np.zeros(3); sb=np.zeros(3)
        for y in range(0,len(a),rows):
            x,z=[v[y:y+rows].astype(np.float64).reshape(-1,3) for v in (a,b)]
            if any(not np.isfinite(v).all() or v.min()<0 or v.max()>=.98 for v in (x,z)): raise ValueError('Invalid flat samples')
            sa+=x.sum(0); sb+=z.sum(0); d=x-z; k=len(d); mu=d.mean(0); delta=mu-mean
            m2+=((d-mu)**2).sum(0)+delta**2*n*k/(n+k); mean+=delta*k/(n+k); n+=k
        if np.any(abs(sa-sb)/n>.005): raise ValueError('Illumination mismatch')
        levels.append((sa+sb)/(2*n)); variances.append(m2/(2*(n-1)))
    if len(levels)<3: raise ValueError('Insufficient pairs')
    levels=np.array(levels); variances=np.array(variances); result=[]
    for c in range(3):
        x=levels[:,c]; y=variances[:,c]
        if np.ptp(x)<.1: raise ValueError('Insufficient range')
        m,v=np.linalg.lstsq(np.column_stack((x,np.ones(len(x)))),y,rcond=None)[0]
        err=np.sqrt(np.mean((m*x+v-y)**2))
        if m<0 or v<=0 or err>.2*y.mean(): raise ValueError('Invalid noise fit')
        result.append(dict(shot=float(m),read=float(np.sqrt(v)),fit_rmse=float(err),levels=len(x)))
    return result


def directional_review(reference,candidate,threshold=.04,near=.01):
    if not 0<threshold<1 or not 0<near<.5: raise ValueError('Invalid thresholds')
    a,b=map(np.asarray,(reference,candidate)); report=p.edge_review(a,b,edge_threshold=threshold)
    vertical=high=low=0
    for y in range(0,len(a),64):
        r=a[y:y+64]; c=b[y:y+64]
        high+=int(((r<1-near)&(c>=1-near)).sum()); low+=int(((r>near)&(c<=near)).sum())
        end=min(y+64,len(a)-1)
        dr=a[y+1:end+1]-a[y:end]; dc=b[y+1:end+1]-b[y:end]
        vertical+=int(((abs(dr)>=threshold)&(dr*dc<0)).sum())
    return dict(report,vertical_gradient_reversals=vertical,new_near_highlight_samples=high,new_near_shadow_samples=low,near_threshold=near,edge_threshold=threshold)


def reopen_bundle(path):
    """Check stored arrays and recompute diagnostics; not a cryptographic signature."""
    with np.load(path,allow_pickle=False) as z:
        if sorted(z.files)!=['candidate','reference','report']: raise ValueError('Unexpected bundle members')
        a,b=z['reference'],z['candidate']; r=json.loads(str(z['report']))
        if r.get('schema')!=1 or r.get('experimental') is not True or r.get('automatic_approval') is not False: raise ValueError('Invalid review policy')
        if p.array_hash(a)!=r['reference_sha256'] or p.array_hash(b)!=r['candidate_sha256'] or p.edge_review(a,b)!=r['diagnostics']: raise ValueError('Bundle integrity mismatch')
        ext=r['provenance'].get('directional_review')
        if ext is not None and directional_review(a,b)!=ext: raise ValueError('Extended diagnostics mismatch')
    return r


def benchmark():
    """Deterministic synthetic reference, blur and overshoot controls; not camera evidence."""
    import cv2
    y,x=np.indices((128,128)); a=(.25+.35*(x>=64)+.035*np.sin(x*1.8)*np.cos(y*1.3)).astype(np.float32)
    a=np.repeat(a[...,None],3,axis=2); blur=cv2.GaussianBlur(a,(0,0),1.5); sharp=a.copy(); sharp[:,63]=.05; sharp[:,64]=.95
    result={}
    for name,b in [('identity',a),('blur',blur),('overshoot',sharp)]:
        result[name]=dict(rmse=float(np.sqrt(np.mean((a-b)**2,dtype=np.float64))),gradient_energy=float(sum(np.mean(np.diff(b,axis=k)**2,dtype=np.float64) for k in (0,1))),diagnostics=directional_review(a,b))
    return dict(synthetic=True,automatic_approval=False,cases=result)


def raw_review(source,dest,algorithm='DCB',space='sRGB',backend=None,metadata_runner=None,calibration=None):
    """Explicit opt-in comparison of two RAW developments; no finished image output."""
    capture=fidelity.capture_metadata(source,**({'runner':metadata_runner} if metadata_runner else {}))
    a,ar=p.develop_record(source,'AHD','Clip',space,backend); b,br=p.develop_record(source,algorithm,'Clip',space,backend)
    if capture['sha256']!=ar['source_sha256'] or ar['source_sha256']!=br['source_sha256'] or fidelity.digest(source)!=capture['sha256']: raise IOError('Source changed')
    a=a.astype(np.float32)/65535; b=b.astype(np.float32)/65535
    provenance=dict(capture=capture,reference_development=ar,candidate_development=br,directional_review=directional_review(a,b),normalization='uint16 / 65535')
    if calibration is not None:
        record,paths=calibration; identity=record['identity']; expected=dict(capture,encoding={'sRGB':'linear-sRGB','Adobe':'linear-AdobeRGB'}.get(space),development_id='AHD/Clip/'+space)
        if any(expected.get(k)!=v for k,v in identity.items()): raise ValueError('Calibration identity mismatch')
        from integrated_quality import verify_evidence
        provenance['calibration']=verify_evidence(record,paths,identity)
    return p.review_bundle(dest,a,b,provenance)


def main():
    cli=argparse.ArgumentParser(description=__doc__); sub=cli.add_subparsers(dest='command',required=True)
    r=sub.add_parser('raw'); r.add_argument('source');r.add_argument('output');r.add_argument('--algorithm',choices=['AHD','DCB','VNG','PPG'],default='DCB');r.add_argument('--space',choices=['sRGB','Adobe'],default='sRGB');r.add_argument('--approve-experimental',action='store_true');r.add_argument('--calibration',help='JSON with record and paths')
    v=sub.add_parser('verify');v.add_argument('bundle');sub.add_parser('benchmark');args=cli.parse_args()
    if args.command=='raw':
        if not args.approve_experimental: cli.error('Explicit experimental approval required')
        cal=json.loads(Path(args.calibration).read_text()) if args.calibration else None
        result=raw_review(args.source,args.output,args.algorithm,args.space,calibration=(cal['record'],cal['paths']) if cal else None)
    elif args.command=='verify': result=reopen_bundle(args.bundle)
    else: result=benchmark()
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':main()
