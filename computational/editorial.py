"""Optional editorial recipes for explicitly sRGB RGB16 images. No geometry or AI synthesis."""
import argparse, os, tempfile
from pathlib import Path
from dataclasses import dataclass
import cv2
import numpy as np
import tifffile
from PIL import Image, ImageCms
if __package__:
    from .composition import load, export, Crop
else:
    from composition import load, export, Crop

@dataclass(frozen=True)
class Recipe:
    fine: float
    local: float
    contrast: float
    saturation: float

PROFILES={
    'Maximum Fidelity':Recipe(0,0,0,0),
    'Editorial Luxury':Recipe(.12,.08,.06,.025),
    'Architectural Precision':Recipe(.22,.10,.035,0),
    'Cinematic Night':Recipe(.05,.04,.035,.02),
    'Portrait Excellence':Recipe(.06,.025,.025,0),
    'Instagram Master':Recipe(.12,.06,.045,.025),
}

def srgb_to_linear(x):
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def linear_to_srgb(x):
    x=np.clip(x,0,1)
    return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)

def validate(a):
    if a.dtype!=np.uint16 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<1:
        raise ValueError('Expected native RGB16 sRGB image')

def process(a, profile='Maximum Fidelity', strength=0., noise=.003, tile=256):
    """Conservative experimental luminance processing; exact identity at zero strength.
    Noise is a caller-supplied linear-light threshold, not measured sensor noise.
    """
    validate(a)
    if profile not in PROFILES or not np.isfinite([strength,noise]).all() or not 0<=strength<=1 or not 0<=noise<=.1 or not isinstance(tile,int) or tile<1: raise ValueError('Invalid settings')
    p=PROFILES[profile]
    if strength==0 or profile=='Maximum Fidelity':return a.copy()
    out=np.empty_like(a); kernel=np.ones((3,3),np.uint8); halo=24
    for y in range(0,len(a),tile):
        lo=max(0,y-halo); hi=min(len(a),y+tile+halo)
        x=srgb_to_linear(a[lo:hi].astype(np.float32)/65535)
        lum=x@np.array([.2126,.7152,.0722],np.float32)
        fine=lum-cv2.GaussianBlur(lum,(7,7),.85)
        broad=lum-cv2.GaussianBlur(lum,(41,41),5)
        def gate(d):return np.sign(d)*np.maximum(np.abs(d)-3*noise,0)
        delta=strength*(p.fine*gate(fine)+p.local*gate(broad))
        target=np.clip(lum+delta,cv2.erode(lum,kernel),cv2.dilate(lum,kernel))
        # gentle midtone contrast; taper to zero at black/white
        target+=strength*p.contrast*target*(1-target)*(2*target-1)
        # protect deep shadows and highlights, and limit RGB gain to avoid clipping
        taper=np.minimum(1,np.minimum(lum/.04,(1-lum)/.12))
        gain=1+(target-lum)*taper/np.maximum(lum,1e-6)
        gain=np.minimum(gain,1/np.maximum(x.max(axis=2),1e-6))
        rgb=x*gain[...,None]
        # Saturation is intentionally disabled for skin-like colors (heuristic only).
        skin=(x[...,0]>x[...,1])&(x[...,1]>x[...,2])&(x[...,0]-x[...,2]>.035)
        sat=strength*p.saturation*(~skin)*taper
        center=(rgb@np.array([.2126,.7152,.0722],np.float32))[...,None]
        chroma=rgb-center
        # bound saturation to gamut, never clip channels as an aesthetic operation
        room=np.where(chroma>0,(1-rgb)/np.maximum(chroma,1e-8),rgb/np.maximum(-chroma,1e-8))
        sat=np.minimum(sat,np.maximum(0,room.min(axis=2)))
        rgb+=chroma*sat[...,None]
        b=np.rint(linear_to_srgb(rgb)*65535).astype(np.uint16)
        # preserve already clipped pixels exactly
        protected=(a[lo:hi]==65535).any(axis=2)|(a[lo:hi]==0).all(axis=2)
        b[protected]=a[lo:hi][protected]
        out[y:min(y+tile,len(a))]=b[y-lo:min(y+tile,len(a))-lo]
    return out

def load_srgb(path):
    path=Path(path)
    if path.suffix.lower()=='.arw':return load(path)
    if path.suffix.lower() not in ('.tif','.tiff'):raise ValueError('Use ARW or tagged RGB16 TIFF')
    with tifffile.TiffFile(path) as tf:
        tag=tf.pages[0].tags.get(34675)
        if not tag:raise ValueError('Missing sRGB profile')
        import io
        name=ImageCms.getProfileName(ImageCms.ImageCmsProfile(io.BytesIO(tag.value))).strip().lower()
        if name not in ('srgb built-in','srgb iec61966-2.1'):raise ValueError('Unsupported color profile; convert explicitly to sRGB first')
    a=load(path);validate(a);return a

def social_copy(a,dest,max_width=1080):
    """Explicit derivative only; no crop or enlargement. Linear-light area reduction."""
    validate(a);dest=Path(dest)
    if dest.suffix.lower() not in ('.jpg','.jpeg') or dest.exists() or not isinstance(max_width,int) or not 1<=max_width<=4096:raise ValueError('New JPEG destination required')
    h,w=a.shape[:2]; scale=min(1,max_width/w,1920/h)
    x=srgb_to_linear(a.astype(np.float32)/65535)
    if scale<1:x=cv2.resize(x,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA)
    # modest output sharpening, opt-in by selecting this derivative; no upscaling
    b=np.rint(linear_to_srgb(x)*65535).astype(np.uint16)
    b=process(b,'Instagram Master',.25)
    im=Image.fromarray(np.rint(b.astype(np.float32)/257).astype(np.uint8))
    dest.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(dir=dest.parent);os.close(fd)
    try:
        im.save(tmp,format='JPEG',quality=98,subsampling=0,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
        with Image.open(tmp) as check:check.load();assert check.size==im.size
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');p.add_argument('--profile',choices=PROFILES,default='Maximum Fidelity');p.add_argument('--strength',type=float,default=0);p.add_argument('--social');p.add_argument('--approve-experimental',action='store_true',help='Explicitly approve a changed derivative after review');args=p.parse_args()
    a=load_srgb(args.source);b=process(a,args.profile,args.strength);h,w=b.shape[:2]
    from detail_review import compare
    report=compare(a,b);print(report)
    if report['blocked']:raise ValueError('New clipping detected; export blocked')
    if not report['automatic_accept'] and not args.approve_experimental:raise ValueError('Changed derivative requires explicit approval after review')
    export(args.source,b,Crop(0,0,w,h),args.output,min_pixels=w*h,min_fraction=1)
    if args.social:social_copy(b,args.social)
if __name__=='__main__':main()
