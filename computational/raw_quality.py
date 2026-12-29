"""Opt-in RAW evaluation tools. No automatic replacement of the reference."""
import argparse, json, os, tempfile
from pathlib import Path
import numpy as np
import cv2


def develop(path, algorithm='AHD', highlight='Clip', space='sRGB', backend=None):
    """Explicit LibRaw options; linear RGB16, no auto brightness or fallback."""
    if algorithm not in ('AHD','DCB','VNG','PPG') or highlight not in ('Clip','Blend','ReconstructDefault') or space not in ('sRGB','Adobe','ProPhoto'):
        raise ValueError('Unsupported RAW configuration')
    if Path(path).suffix.lower()!='.arw': raise ValueError('Expected Sony ARW')
    if backend is None:
        import rawpy as backend
    with backend.imread(str(path)) as raw:
        a=raw.postprocess(demosaic_algorithm=getattr(backend.DemosaicAlgorithm,algorithm),highlight_mode=getattr(backend.HighlightMode,highlight),output_color=getattr(backend.ColorSpace,space),gamma=(1,1),no_auto_bright=True,use_camera_wb=True,output_bps=16)
    if a.dtype!=np.uint16 or a.ndim!=3 or a.shape[2]!=3: raise ValueError('Unexpected RAW output')
    return a


def fit_noise(pairs):
    """Fit variance = shot*signal + read_variance from repeated uniform flat pairs.
    Inputs normalized linear sensor samples, same ISO, exposure and temperature within each pair.
    Supply at least three distinct illumination levels. No default calibration.
    """
    levels=[]; variances=[]
    for a,b in pairs:
        a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
        if a.shape!=b.shape or a.size<256 or not np.isfinite(a).all() or not np.isfinite(b).all() or min(a.min(),b.min())<0 or max(a.max(),b.max())>=.98: raise ValueError('Invalid flat pair')
        if abs(a.mean()-b.mean())>.005: raise ValueError('Flat pair illumination mismatch')
        levels.append((a.mean()+b.mean())/2); variances.append(np.var(a-b,ddof=1)/2)
    if len(levels)<3 or np.ptp(levels)<.1: raise ValueError('Insufficient calibration range')
    m,c=np.linalg.lstsq(np.column_stack((levels,np.ones(len(levels)))),variances,rcond=None)[0]
    if m<0 or c<=0: raise ValueError('Nonphysical calibration')
    pred=m*np.array(levels)+c; err=np.sqrt(np.mean((pred-variances)**2))
    if err> .2*np.mean(variances): raise ValueError('Poor noise fit')
    return dict(shot=float(m),read=float(np.sqrt(c)),fit_rmse=float(err),levels=len(levels))


def suppress_false_color(rgb, mask, strength=.5):
    """Only caller-approved artifact regions; median chroma, fixed green, no new clipping.
    This is not automatic false-color detection; legitimate chroma can be lost.
    """
    a=np.asarray(rgb); mask=np.asarray(mask)
    if a.dtype!=np.uint16 or a.ndim!=3 or a.shape[2]!=3 or mask.dtype!=bool or mask.shape!=a.shape[:2] or not np.isfinite(strength) or not 0<=strength<=1: raise ValueError('Invalid chroma inputs')
    out=a.copy(); safe=mask & (a>0).all(axis=2)&(a<65535).all(axis=2)
    for c in (0,2):
        d=a[...,c].astype(np.float32)-a[...,1]; med=cv2.medianBlur(d,3)
        target=np.rint(a[...,c]+strength*(med-d)); ok=safe&(target>0)&(target<65535)
        out[...,c][ok]=target[ok].astype(np.uint16)
    return out


def highlight_candidate(reference, candidate, threshold=65000):
    """Restrict alternate highlight development to near-clipped reference pixels.
    No claim that reconstructed channels represent measured detail. Reject new clipping.
    """
    a,b=np.asarray(reference),np.asarray(candidate)
    if a.dtype!=np.uint16 or b.dtype!=np.uint16 or a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or not 60000<=threshold<=65535: raise ValueError('Invalid highlight inputs')
    eligible=(a.max(axis=2)>=threshold)&~np.any(((b==65535)&(a<65535))|((b==0)&(a>0)),axis=2)
    # Never replace completely clipped pixels with invented color.
    eligible &= ~(a==65535).all(axis=2)
    out=a.copy(); out[eligible]=b[eligible]
    return out,eligible


# D65 linear RGB matrices. ProPhoto is D50 and deliberately not accepted here.
_SRGB=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
_ADOBE=np.array([[.5767309,.1855540,.1881852],[.2973769,.6273491,.0752741],[.0270343,.0706872,.9911085]])

def convert_linear(rgb, source, target):
    """Float wide-gamut conversion with explicit out-of-gamut mask; never clips."""
    spaces={'sRGB':_SRGB,'Adobe':_ADOBE}; a=np.asarray(rgb,dtype=np.float64)
    if source not in spaces or target not in spaces or a.ndim!=3 or a.shape[2]!=3 or not np.isfinite(a).all(): raise ValueError('Invalid linear color input')
    out=a.copy() if source==target else a@np.linalg.solve(spaces[target],spaces[source]).T
    return out,((out< -1e-7)|(out>1+1e-7)).any(axis=2)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output',help='New NPZ evaluation bundle, not a display-ready TIFF');p.add_argument('--algorithm',choices=['AHD','DCB','VNG','PPG'],default='DCB');p.add_argument('--highlight',choices=['Clip','Blend','ReconstructDefault'],default='Clip');p.add_argument('--space',choices=['sRGB','Adobe','ProPhoto'],default='sRGB');p.add_argument('--approve-experimental',action='store_true');args=p.parse_args()
    if not args.approve_experimental: p.error('Explicit experimental approval required')
    dest=Path(args.output)
    if dest.suffix.lower()!='.npz' or dest.exists():p.error('New NPZ output required')
    a=develop(args.source,'AHD','Clip',args.space);b=develop(args.source,args.algorithm,args.highlight,args.space)
    if a.shape!=b.shape:raise ValueError('Geometry mismatch')
    if args.highlight!='Clip':
        # Compare alternate highlight mode to the same demosaicer without reconstruction.
        baseline=develop(args.source,args.algorithm,'Clip',args.space);b,_=highlight_candidate(baseline,b)
    meta=json.dumps(dict(encoding='linear RGB16',space=args.space,reference='AHD/Clip',algorithm=args.algorithm,highlight=args.highlight,experimental=True))
    # Exclusive publication; never overwrite existing files. Temporary file on same volume.
    fd,tmp=tempfile.mkstemp(dir=dest.parent,suffix='.npz');os.close(fd)
    try:
        np.savez(tmp,reference=a,candidate=b,metadata=meta)
        with np.load(tmp,allow_pickle=False) as check:
            if not np.array_equal(check['reference'],a) or not np.array_equal(check['candidate'],b) or str(check['metadata'])!=meta:raise IOError('Verification failed')
        os.link(tmp,dest)
    finally:os.unlink(tmp)

if __name__=='__main__':main()


def tone_ramp_artifacts(reference, candidate, *, shadow_limit=.05, highlight_start=.8):
    """Detect reversals in a known ascending ramp and newly crushed shadows."""
    a, b = np.asarray(reference, float), np.asarray(candidate, float)
    if (a.ndim != 1 or a.shape != b.shape or len(a) < 2
            or not np.isfinite(a).all() or not np.isfinite(b).all()
            or a.min() < 0 or a.max() > 1 or np.any(np.diff(a) < 0)
            or not 0 < shadow_limit < highlight_start < 1):
        raise ValueError("Expected a normalized ascending reference ramp")
    return dict(highlight_reversals=int(np.sum((a[1:] >= highlight_start)&(np.diff(b) < 0))),
                crushed_shadows=int(np.sum((a > 0)&(a <= shadow_limit)&(b <= 0))),
                out_of_range=int(np.sum((b < 0)|(b > 1))))
