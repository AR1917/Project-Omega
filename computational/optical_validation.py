"""Opt-in optical evidence and readiness checks; never writes camera settings or RAWs."""
import argparse
import importlib.util
import json
import shutil
from pathlib import Path
import cv2
import numpy as np
import capture_validation as v
import fidelity


def protocol(lens):
    """Proposed controlled capture matrix, not measured lens performance."""
    choices={'24-70 GM II':([24,35,50,70],[2.8,4,5.6,8,11]),'50 F1.8':([50],[1.8,2.8,4,5.6,8,11])}
    if lens not in choices: raise ValueError('Unsupported protocol lens')
    focal,apertures=choices[lens]
    return dict(camera='ILCE-7M2',lens=lens,proposed=True,conditions=['Tripod; stationary flat slanted-edge target; stable diffuse light','RAW full-frame; fixed ISO 100; manual exposure adjusted per aperture without clipping','Disable stabilization on rigid tripod if appropriate; remote or delayed release','Refocus independently before each capture; keep target distance and framing fixed per focal length','Record exact EXIF lens identity, target distance, illumination and center/corner patch coordinates'],series=[dict(focal_mm=f,aperture=a,repeats=3) for f in focal for a in apertures],regions=['center','top-left','top-right','bottom-left','bottom-right'])


def alignment(reference,candidate,max_shift=.25,min_response=.65,min_correlation=.90):
    """Conservative translation-only check on green-channel linear data. No resampling."""
    a,b=map(v.p._linear,(reference,candidate))
    if a.shape!=b.shape or min(a.shape[:2])<32 or not np.isfinite([max_shift,min_response,min_correlation]).all() or not 0<max_shift<=1 or not 0<min_response<=1 or not 0<min_correlation<=1: raise ValueError('Invalid alignment inputs')
    # Cap FFT memory; downsampling would hide subpixel displacement, so reject oversized patches.
    if a.shape[0]*a.shape[1]>1024**2: raise ValueError('Use matched native-pixel patches <= 1 megapixel')
    x,y=[np.ascontiguousarray(z[:,:,1],dtype=np.float32) for z in (a,b)]
    if min(x.std(),y.std())<.005: raise ValueError('Insufficient target contrast')
    corr=float(np.corrcoef(x.ravel(),y.ravel())[0,1]); window=cv2.createHanningWindow((x.shape[1],x.shape[0]),cv2.CV_32F)
    shift,response=cv2.phaseCorrelate(x.copy(),y.copy(),window)
    reverse,rr=cv2.phaseCorrelate(y.copy(),x.copy(),window)
    consistent=float(np.hypot(shift[0]+reverse[0],shift[1]+reverse[1]))
    passed=bool(np.isfinite([*shift,*reverse,response,rr,corr]).all() and np.hypot(*shift)<=max_shift and consistent<=.25 and min(response,rr)>=min_response and corr>=min_correlation)
    return dict(shift=list(shift),response=float(min(response,rr)),correlation=corr,closure_pixels=consistent,passed=passed,automatic_alignment=False)


def guarded_repeatability(frames,shot,read_variance,grid=3):
    frames=list(frames)
    if not 3<=len(frames)<=16: raise ValueError('3–16 captures required')
    checks=[alignment(frames[0],a) for a in frames[1:]]
    if not all(r['passed'] for r in checks): raise ValueError('Focus comparison alignment failed')
    return dict(v.focus_repeatability(frames,shot,read_variance,grid),alignment=checks)


def replay_lens(paths,record):
    """Exact recalculation on same patch bytes; no claim of authenticated optical provenance."""
    fresh=v.lens_evidence(paths,record['identity'],record['slope'],record['intercept'])
    if fresh!=record: raise ValueError('Lens evidence replay mismatch')
    return dict(exact=True,patch_sha256=fresh['patch_sha256'],median=fresh['median'])


def readiness(root):
    """Read-only environment/fixture inventory; presence does not imply successful validation."""
    root=Path(root).resolve(strict=True)
    if not root.is_dir(): raise ValueError('Fixture directory required')
    fixtures=[dict(path=p.name,sha256=fidelity.digest(p)) for p in sorted(root.iterdir()) if p.is_file() and not p.is_symlink() and p.suffix.lower()=='.arw']
    dependencies=dict(rawpy=importlib.util.find_spec('rawpy') is not None,exiftool=shutil.which('exiftool') is not None,java=shutil.which('java') is not None,adb=shutil.which('adb') is not None)
    return dict(dependencies=dependencies,fixtures=fixtures,distinct_fixtures=len({f['sha256'] for f in fixtures}),raw_validation_prerequisites=bool(fixtures and dependencies['rawpy'] and dependencies['exiftool']),physical_camera_validated=False,android_build_validated=False,macos_validated=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    a=sub.add_parser('protocol');a.add_argument('lens');b=sub.add_parser('readiness');b.add_argument('root')
    args=parser.parse_args();print(json.dumps(protocol(args.lens) if args.command=='protocol' else readiness(args.root),indent=2,allow_nan=False))
