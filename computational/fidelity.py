"""Opt-in provenance, calibrated diagnostics and lossless RGB16 export. No RAW writes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from io import BytesIO
import numpy as np
import tifffile
from PIL import ImageCms


def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def capture_metadata(path, runner=subprocess.run):
    """Read explicit EXIF tags using local ExifTool; never infer missing focus or lens."""
    p=Path(path).resolve(strict=True)
    if p.suffix.lower()!='.arw': raise ValueError('Sony ARW required')
    before=digest(p)
    tags=['Make','Model','LensModel','FocalLength','FNumber','ExposureTime','ISO']
    result=runner(['exiftool','-j','-n','-EXIF:Make','-EXIF:Model','-EXIF:LensModel','-EXIF:FocalLength','-EXIF:FNumber','-EXIF:ExposureTime','-EXIF:ISO',str(p)],check=True,capture_output=True,text=True,timeout=30)
    records=json.loads(result.stdout)
    if not isinstance(records,list) or len(records)!=1: raise ValueError('Unexpected metadata response')
    r=records[0]
    if r.get('Make','').upper()!='SONY' or r.get('Model')!='ILCE-7M2' or not isinstance(r.get('LensModel'),str) or not r['LensModel'].strip(): raise ValueError('Explicit a7 II and lens metadata required')
    for k in tags[3:]:
        if type(r.get(k)) not in (int,float) or not np.isfinite(r[k]) or r[k]<=0: raise ValueError('Missing or invalid '+k)
    if int(r['ISO'])!=r['ISO']: raise ValueError('Invalid ISO')
    if digest(p)!=before: raise IOError('Source changed during inspection')
    return dict(camera=r['Model'],lens=r['LensModel'],focal_mm=r['FocalLength'],aperture=r['FNumber'],seconds=r['ExposureTime'],iso=int(r['ISO']),sha256=before)


def validate_profile(profile,capture,encoding):
    """Exact capture/processing identity, no extrapolation or implicit noise units."""
    keys=('camera','lens','focal_mm','aperture','iso','encoding')
    if profile.get('schema')!=1 or encoding not in ('linear-sRGB','linear-AdobeRGB'): raise ValueError('Unsupported profile')
    expected=dict(capture,encoding=encoding)
    if expected.get('camera')!='ILCE-7M2' or any(k not in profile or k not in expected or profile[k]!=expected[k] for k in keys): raise ValueError('Calibration identity mismatch')
    if profile.get('units')!='normalized-linear-rgb-variance' or not isinstance(profile.get('calibration_sha256'),str) or len(profile['calibration_sha256'])!=64 or any(c not in '0123456789abcdef' for c in profile['calibration_sha256']): raise ValueError('Calibration provenance/units required')
    shot,read=profile.get('shot'),profile.get('read_variance')
    if type(shot) not in (int,float) or type(read) not in (int,float) or not np.isfinite([shot,read]).all() or not 0<=shot<=1 or not 0<read<=1: raise ValueError('Invalid noise coefficients')
    return float(shot),float(read)


def export_rgb16(dest,image,icc):
    """Preserve supplied RGB profile bytes and samples; caller must establish correct encoding."""
    p=Path(dest); a=np.asarray(image)
    if p.suffix.lower() not in ('.tif','.tiff') or p.exists() or a.dtype!=np.uint16 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<1: raise ValueError('New RGB16 TIFF required')
    if not isinstance(icc,bytes) or not icc or len(icc)>16*1024*1024: raise ValueError('Explicit ICC required')
    profile=ImageCms.getOpenProfile(BytesIO(icc))
    if profile.profile.xcolor_space.strip()!='RGB': raise ValueError('RGB ICC required')
    fd,tmp=tempfile.mkstemp(suffix='.tif',dir=p.parent); os.close(fd)
    try:
        tifffile.imwrite(tmp,a,photometric='rgb',iccprofile=icc,compression=None,metadata=None)
        with tifffile.TiffFile(tmp) as t:
            page=t.pages[0]
            if len(t.pages)!=1 or page.tags[34675].value!=icc or page.photometric!=2: raise IOError('Color profile verification failed')
        b=tifffile.memmap(tmp,mode='r')
        try:
            if b.dtype!=a.dtype or b.shape!=a.shape or any(not np.array_equal(b[y:y+128],a[y:y+128]) for y in range(0,len(a),128)): raise IOError('Pixel verification failed')
        finally: del b
        os.link(tmp,p)
    finally: os.unlink(tmp)
    return p


def texture_diagnostics(reference,candidate,shot,read_variance,tile=64):
    """Coordinate-matched, reference-noise-adjusted gradient energy; not resolution proof."""
    a,b=map(np.asarray,(reference,candidate))
    if a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<8 or any(x.dtype!=np.float32 or not np.isfinite(x).all() or x.min()<0 or x.max()>1 for x in (a,b)) or not np.isfinite([shot,read_variance]).all() or shot<0 or read_variance<=0 or type(tile)!=int or not 8<=tile<=512: raise ValueError('Invalid linear RGB diagnostics')
    rows=[]
    for y in range(0,len(a),tile):
        for x in range(0,a.shape[1],tile):
            r=a[y:y+tile,x:x+tile]; c=b[y:y+tile,x:x+tile]
            if min(r.shape[:2])<8: continue
            energy=[]; observed=[]; count=0
            for axis in (0,1):
                r0,r1=(r[:-1],r[1:]) if axis==0 else (r[:,:-1],r[:,1:]); c0,c1=(c[:-1],c[1:]) if axis==0 else (c[:,:-1],c[:,1:])
                ok=(r0>.02)&(r1>.02)&(r0<.95)&(r1<.95)&(c0>.02)&(c1>.02)&(c0<.95)&(c1<.95)
                if not ok.any(): continue
                energy.append(float(np.sum(((r1-r0)**2-shot*(r0+r1)-2*read_variance)[ok],dtype=np.float64)))
                observed.append(float(np.sum(((c1-c0)**2)[ok],dtype=np.float64))); count+=int(ok.sum())
            if count: rows.append(dict(x=x,y=y,samples=count,reference_signal_energy=max(0.,sum(energy)/count),candidate_observed_energy=sum(observed)/count))
    if not rows: raise ValueError('No usable texture regions')
    return rows


def review(source,profile_path,reference,candidate,encoding):
    capture=capture_metadata(source)
    paths=(profile_path,reference,candidate)
    hashes=[digest(p) for p in paths]
    profile=json.loads(Path(profile_path).read_text())
    shot,read=validate_profile(profile,capture,encoding)
    a,b=[np.load(p,allow_pickle=False,mmap_mode='r') for p in (reference,candidate)]
    tiles=texture_diagnostics(a,b,shot,read)
    if [digest(p) for p in paths]!=hashes or digest(source)!=capture['sha256']: raise IOError('Review inputs changed')
    return dict(capture=capture,encoding=encoding,profile_sha256=hashes[0],reference_sha256=hashes[1],candidate_sha256=hashes[2],tiles=tiles,experimental=True,automatic_approval=False,warning='Caller must verify array provenance, alignment, encoding and calibration; candidate noise is unknown.')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source'); p.add_argument('profile'); p.add_argument('reference'); p.add_argument('candidate'); p.add_argument('--encoding',required=True,choices=['linear-sRGB','linear-AdobeRGB']); args=p.parse_args()
    print(json.dumps(review(args.source,args.profile,args.reference,args.candidate,args.encoding),allow_nan=False,indent=2))

if __name__=='__main__': main()


def linear_color_ratio_error(reference, candidate):
    """RMS chromaticity error on lit pixels of a matched linear RGB pair."""
    ref, out = np.asarray(reference, float), np.asarray(candidate, float)
    if (ref.shape != out.shape or ref.ndim < 1 or ref.shape[-1] != 3
            or not np.isfinite(ref).all() or not np.isfinite(out).all()
            or (ref < 0).any() or (out < 0).any()):
        raise ValueError("Expected matched nonnegative linear RGB")
    valid = ref.sum(axis=-1) > 1e-8
    if not valid.any():
        raise ValueError("No illuminated reference colors")
    def ratios(image):
        rgb = image[valid]
        return rgb/np.maximum(rgb.sum(axis=-1, keepdims=True), 1e-8)
    error = ratios(ref)-ratios(out)
    return float(np.sqrt(np.mean(error*error)))


def delta_e2000(reference_lab, candidate_lab):
    """CIEDE2000 at unit parametric factors, with CIE Lab values on the last axis."""
    a, b = np.asarray(reference_lab, float), np.asarray(candidate_lab, float)
    if (a.shape != b.shape or a.ndim == 0 or a.shape[-1] != 3
            or not np.isfinite(a).all() or not np.isfinite(b).all()
            or np.any(np.abs(a) > 200) or np.any(np.abs(b) > 200)):
        raise ValueError("Expected finite CIE Lab pairs")
    l1, a1, b1 = np.moveaxis(a, -1, 0)
    l2, a2, b2 = np.moveaxis(b, -1, 0)
    avg_chroma = (np.hypot(a1,b1)+np.hypot(a2,b2))/2
    adjustment = .5*(1-np.sqrt(avg_chroma**7/(avg_chroma**7+25**7)))
    a1, a2 = a1*(1+adjustment), a2*(1+adjustment)
    c1, c2 = np.hypot(a1,b1), np.hypot(a2,b2)
    h1, h2 = np.mod(np.degrees(np.arctan2(b1,a1)),360), np.mod(np.degrees(np.arctan2(b2,a2)),360)
    dh = h2-h1
    zero_chroma = c1*c2 == 0
    dh = np.where(zero_chroma,0,np.where(dh>180,dh-360,np.where(dh < -180,dh+360,dh)))
    avg_l, avg_c = (l1+l2)/2, (c1+c2)/2
    total_h = h1+h2
    avg_h = np.where(zero_chroma,total_h,np.where(np.abs(h1-h2)<=180,total_h/2,
                         np.where(total_h<360,(total_h+360)/2,(total_h-360)/2)))
    def cosine(degrees):
        return np.cos(np.radians(degrees))
    t = 1-.17*cosine(avg_h-30)+.24*cosine(2*avg_h)+.32*cosine(3*avg_h+6)-.20*cosine(4*avg_h-63)
    sl = 1+.015*(avg_l-50)**2/np.sqrt(20+(avg_l-50)**2)
    sc, sh = 1+.045*avg_c, 1+.015*avg_c*t
    rt = -2*np.sqrt(avg_c**7/(avg_c**7+25**7))*np.sin(np.radians(60*np.exp(-((avg_h-275)/25)**2)))
    light, chroma = (l2-l1)/sl, (c2-c1)/sc
    hue = 2*np.sqrt(c1*c2)*np.sin(np.radians(dh/2))/sh
    return np.sqrt(np.maximum(0, light**2+chroma**2+hue**2+rt*chroma*hue))
