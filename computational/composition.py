"""Local, non-destructive composition editor. Coordinates are normalized only in preferences."""
import argparse, json, math, os, tempfile, hashlib, time
from pathlib import Path
from dataclasses import dataclass, asdict
import cv2
import numpy as np
import tifffile

FORMATS={'original':None,'landscape':3/2,'portrait':2/3,'instagram':4/5,'square':1.,'wallpaper':16/9}
@dataclass(frozen=True)
class Crop:
    x:int; y:int; w:int; h:int; score:float=0.; style:str='manual'
    @property
    def pixels(self): return self.w*self.h

def load(path):
    path=Path(path)
    if path.suffix.lower()=='.arw':
        import rawpy
        with rawpy.imread(str(path)) as raw:
            return raw.postprocess(use_camera_wb=True,no_auto_bright=True,output_bps=16,gamma=(2.4,12.92),output_color=rawpy.ColorSpace.sRGB)
    a=tifffile.imread(path) if path.suffix.lower() in ('.tif','.tiff') else cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    if a is None: raise ValueError('Unreadable image')
    if path.suffix.lower() not in ('.tif','.tiff'): a=cv2.cvtColor(a,cv2.COLOR_BGR2RGB)
    if a.ndim!=3 or a.shape[2]!=3 or a.dtype not in (np.uint8,np.uint16): raise ValueError('Expected 8/16-bit RGB')
    return a

def preview(a,limit=1000):
    h,w=a.shape[:2]; s=min(1,limit/max(h,w)); b=cv2.resize(a,(max(1,round(w*s)),max(1,round(h*s))),interpolation=cv2.INTER_AREA)
    return (b/257).astype('uint8') if b.dtype==np.uint16 else b

def analyze(a):
    b=preview(a); h,w=b.shape[:2]; g=cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
    face=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    boxes=[(x/w,y/h,(x+ww)/w,(y+hh)/h,'face') for x,y,ww,hh in face.detectMultiScale(g,1.1,5,minSize=(24,24))]
    hog=cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    if min(h,w)>=128:
        people,_=hog.detectMultiScale(b,winStride=(8,8),padding=(8,8),scale=1.08)
        boxes += [(x/w,y/h,min(1,(x+ww)/w),min(1,(y+hh)/h),'person') for x,y,ww,hh in people]
    f=g.astype('float32')/255; sal=np.abs(f-cv2.GaussianBlur(f,(0,0),5))+np.abs(cv2.Laplacian(f,cv2.CV_32F))*.25
    sal=cv2.GaussianBlur(sal,(0,0),4); sal/=max(float(sal.max()),1e-6)
    edges=cv2.Canny(g,60,150); lines=cv2.HoughLinesP(edges,1,np.pi/180,50,minLineLength=max(20,w//5),maxLineGap=12)
    segments=[]; angles=[]; vertical=[]
    for line in ([] if lines is None else lines[:,0]):
        x,y,X,Y=map(int,line); angle=(math.degrees(math.atan2(Y-y,X-x))+90)%180-90
        segments.append((x/w,y/h,X/w,Y/h))
        if abs(angle)<=12: angles.append(angle)
        if abs(angle)>=75: vertical.append((x/w,y/h,X/w,Y/h))
    horizon=float(np.median(angles)) if len(angles)>=3 and np.std(angles)<2 else None
    # Long vertical edges are protected as architectural detail, not semantic building detection.
    for x,y,X,Y in vertical:
        if abs(Y-y)>.35: boxes.append((max(0,min(x,X)-.01),min(y,Y),min(1,max(x,X)+.01),max(y,Y),'structure'))
    # Flag high-contrast connected regions touching a frame boundary for review.
    n,labels,stats,_=cv2.connectedComponentsWithStats((sal>.55).astype(np.uint8))
    distractions=[]
    for x,y,ww,hh,area in stats[1:]:
        if area>=20 and (x<.05*w or y<.05*h or x+ww>.95*w or y+hh>.95*h):
            distractions.append((float(x/w),float(y/h),float((x+ww)/w),float((y+hh)/h)))
    return {'saliency':sal,'boxes':boxes,'lines':segments,'horizon':horizon,'vertical':vertical,'boundary_flags':distractions}

def valid(c,w,h,boxes,min_pixels,min_fraction):
    return (c.x>=0 and c.y>=0 and c.w>0 and c.h>0 and c.x+c.w<=w and c.y+c.h<=h and c.pixels>=min_pixels and c.pixels>=w*h*min_fraction and all(c.x<=x*w+1 and c.y<=y*h+1 and c.x+c.w>=X*w-1 and c.y+c.h>=Y*h-1 for x,y,X,Y,_ in boxes))

def propose(a,analysis,format='original',aggression=0.,min_pixels=8_000_000,preferences=None,limit=8):
    if format not in FORMATS or not 0<=aggression<=1 or min_pixels<1: raise ValueError('Invalid settings')
    h,w=a.shape[:2]
    ratio=FORMATS[format] or w/h
    if aggression == 0 and abs(w-ratio*h) > max(1.,ratio):
        return []
    sal=analysis['saliency']; sh,sw=sal.shape; scale=min(1,180/max(sh,sw)); sal=cv2.resize(sal,(max(1,round(sw*scale)),max(1,round(sh*scale))),interpolation=cv2.INTER_AREA); sh,sw=sal.shape; total=float(sal.sum()); out=[]; seen=set(); fraction=1-.65*aggression
    for scale in np.linspace(1,math.sqrt(fraction),6):
        cw=min(w,round(min(w,h*ratio)*scale)); ch=min(h,round(cw/ratio))
        for x in np.linspace(0,w-cw,9):
            for y in np.linspace(0,h-ch,9):
                c=Crop(round(x),round(y),cw,ch); key=(c.x,c.y,c.w,c.h)
                if key in seen or not valid(c,w,h,analysis['boxes'],min_pixels,fraction): continue
                seen.add(key); z=sal[round(c.y/h*sh):round((c.y+c.h)/h*sh),round(c.x/w*sw):round((c.x+c.w)/w*sw)]
                if not z.size: continue
                mass=float(z.sum()); yy,xx=np.indices(z.shape); cx=float((xx*z).sum()/max(mass,1e-6)/max(1,z.shape[1]-1)); cy=float((yy*z).sum()/max(mass,1e-6)/max(1,z.shape[0]-1))
                if mass<1e-6: cx=cy=.5
                thirds=1-min(math.hypot(cx-i,cy-j) for i in (1/3,2/3) for j in (1/3,2/3)); golden=1-min(math.hypot(cx-i,cy-j) for i in (.382,.618) for j in (.382,.618)); symmetry=1-float(np.mean(abs(z-z[:,::-1]))); balance=1-math.hypot(cx-.5,cy-.5)
                edge=float(np.mean(np.concatenate([z[0],z[-1],z[:,0],z[:,-1]])))
                leading=0.
                for lx,ly,LX,LY in analysis['lines']:
                    if c.x<=lx*w<=c.x+c.w and c.y<=ly*h<=c.y+c.h and c.x<=LX*w<=c.x+c.w and c.y<=LY*h<=c.y+c.h: leading+=math.hypot(LX-lx,LY-ly)
                styles={'thirds':thirds,'golden':golden,'symmetry':symmetry,'balance':balance,'leading':min(1,leading/4)}; pref=preferences or {}; style=max(styles,key=lambda k:styles[k]+min(.15,.02*pref.get(k,0)))
                score=.48*(mass/max(total,1e-6) if total else 1)+.25*c.pixels/(w*h)+.2*styles[style]+.05*balance-.08*edge+min(.05,.005*pref.get(style,0))
                out.append(Crop(*key,float(score),style))
    out.sort(key=lambda c:c.score,reverse=True); result=[]
    for c in out:
        if all(abs(c.x-d.x)+abs(c.y-d.y)+abs(c.w-d.w)+abs(c.h-d.h)>.025*(w+h) for d in result): result.append(c)
        if len(result)>=limit: break
    return result

def straighten(a,angle):
    if not math.isfinite(angle) or abs(angle)>12: raise ValueError('Unsafe rotation')
    h,w=a.shape[:2]; m=cv2.getRotationMatrix2D(((w-1)/2,(h-1)/2),angle,1); mask=cv2.warpAffine(np.ones((h,w),np.uint8),m,(w,h),flags=cv2.INTER_NEAREST)
    return cv2.warpAffine(a,m,(w,h),flags=cv2.INTER_LANCZOS4),mask

def perspective(a,quad):
    h,w=a.shape[:2]; q=np.asarray(quad,np.float32)
    if q.shape!=(4,2) or not np.isfinite(q).all() or (q<0).any() or (q>1).any() or not cv2.isContourConvex(q) or cv2.contourArea(q,oriented=True)<.5: raise ValueError('Unsafe perspective quadrilateral')
    q=q*np.array([w-1,h-1],np.float32); W=int(min(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[3]))); H=int(min(np.linalg.norm(q[3]-q[0]),np.linalg.norm(q[2]-q[1])))
    if min(W,H)<2: raise ValueError('Degenerate perspective')
    m=cv2.getPerspectiveTransform(q,np.float32([[0,0],[W-1,0],[W-1,H-1],[0,H-1]])); return cv2.warpPerspective(a,m,(W,H),flags=cv2.INTER_LANCZOS4)

def export(source,a,c,dest,boxes=(),min_pixels=8_000_000,min_fraction=.35,mask=None):
    source,dest=Path(source),Path(dest); h,w=a.shape[:2]
    if dest.suffix.lower() not in ('.tif','.tiff') or source.resolve()==dest.resolve() or dest.exists(): raise ValueError('New TIFF destination required')
    if not valid(c,w,h,boxes,min_pixels,min_fraction): raise ValueError('Crop violates protection or resolution')
    if mask is not None and not mask[c.y:c.y+c.h,c.x:c.x+c.w].all(): raise ValueError('Crop includes empty rotation border')
    dest.parent.mkdir(parents=True,exist_ok=True); fd,tmp=tempfile.mkstemp(suffix='.tif',dir=dest.parent); os.close(fd)
    try:
        icc=None
        if source.suffix.lower()=='.arw':
            from PIL import ImageCms
            icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        elif source.suffix.lower() in ('.tif','.tiff'):
            with tifffile.TiffFile(source) as tf:
                tag=tf.pages[0].tags.get(34675); icc=tag.value if tag else None
        tifffile.imwrite(tmp,a[c.y:c.y+c.h,c.x:c.x+c.w],photometric='rgb',compression=None,iccprofile=icc)
        # Verify lossless pixel round-trip before publishing the master.
        restored=tifffile.memmap(tmp,mode='r')
        try:
            expected=a[c.y:c.y+c.h,c.x:c.x+c.w]
            if restored.shape!=expected.shape or restored.dtype!=expected.dtype or any(not np.array_equal(restored[y:y+128],expected[y:y+128]) for y in range(0,c.h,128)):
                raise IOError('TIFF pixel verification failed')
        finally: del restored
        os.link(tmp,dest) # atomic no-overwrite publication
    finally: os.unlink(tmp)
    return dest

def preferences(path,style=None):
    p=Path(path); data=json.loads(p.read_text()) if p.exists() else {}
    if style in ('thirds','golden','symmetry','balance','leading'):
        data[style]=min(30,data.get(style,0)+1); p.parent.mkdir(parents=True,exist_ok=True); fd,tmp=tempfile.mkstemp(dir=p.parent); os.close(fd)
        try: Path(tmp).write_text(json.dumps(data)); os.replace(tmp,p)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    return data

def batch(folder,out,format='original',aggression=0.,min_pixels=8_000_000,watch=False):
    folder,out=Path(folder).resolve(),Path(out).resolve()
    if folder==out: raise ValueError('Separate output folder required')
    out.mkdir(parents=True,exist_ok=True); seen={}; stable={}
    while True:
        for p in sorted(folder.iterdir()):
            if p.suffix.lower() not in ('.arw','.tif','.tiff','.jpg','.jpeg','.png') or not p.is_file(): continue
            st=p.stat(); key=(st.st_size,st.st_mtime_ns)
            if watch and stable.get(p)!=key: stable[p]=key; continue
            if seen.get(p)==key: continue
            try:
                a=load(p); info=analyze(a); cs=propose(a,info,format,aggression,min_pixels)
                # Watch/batch produce proposals only, never approve or export automatically.
                target=out/(p.name+'.'+hashlib.sha256(str(key).encode()).hexdigest()[:12]+'.json')
                fd,tmp=tempfile.mkstemp(dir=out); os.close(fd)
                try:
                    with open(tmp,'w') as f: json.dump({'source':str(p),'size':list(a.shape[:2]),'crops':[asdict(c) for c in cs],'protected':info['boxes'],'horizon':info['horizon'],'boundary_flags':info['boundary_flags']},f,default=lambda x:float(x))
                    os.link(tmp,target)
                finally: os.unlink(tmp)
            except FileExistsError: pass
            except Exception as e: print(f'{p}: {e}',flush=True)
            seen[p]=key
        if not watch: return
        time.sleep(3)

def main():
    p=argparse.ArgumentParser(); p.add_argument('folder'); p.add_argument('output'); p.add_argument('--format',choices=FORMATS,default='original'); p.add_argument('--aggression',type=float,default=0.); p.add_argument('--min-pixels',type=int,default=8_000_000); p.add_argument('--watch',action='store_true'); a=p.parse_args(); batch(a.folder,a.output,a.format,a.aggression,a.min_pixels,a.watch)
if __name__=='__main__': main()
