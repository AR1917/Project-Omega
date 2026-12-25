"""Offline linear RGB stacker. Inputs must share exposure unless EV offsets supplied."""
import argparse
import cv2
import numpy as np
import tifffile

def read(path):
    if path.lower().endswith('.arw'):
        import rawpy
        with rawpy.imread(path) as r:
            return r.postprocess(gamma=(1,1), no_auto_bright=True, use_camera_wb=False, use_auto_wb=False, user_wb=[1,1,1,1], output_bps=16).astype(np.float32)/65535
    a=tifffile.imread(path)
    if a.dtype != np.uint16 or a.ndim!=3 or a.shape[2]!=3: raise ValueError('Expected linear uint16 RGB TIFF')
    return a.astype(np.float32)/65535

def gray(a): return cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
def sharpness(a): return float(cv2.Laplacian(gray(a),cv2.CV_32F).var())
def align(ref,a):
    if ref.shape!=a.shape: raise ValueError('Frame dimensions differ')
    g,h=gray(ref),gray(a)
    scale=min(1,1000/max(g.shape)); size=(round(g.shape[1]*scale),round(g.shape[0]*scale))
    g,h=[cv2.resize(x,size) for x in (g,h)]
    m=np.eye(2,3,dtype=np.float32)
    shift,_=cv2.phaseCorrelate(g,h)
    m[:,2]=shift
    mask=np.zeros(g.shape,np.uint8); margin=max(8,int(max(abs(v) for v in shift))+4); mask[margin:-margin,margin:-margin]=255
    score,m=cv2.findTransformECC(g,h,m,cv2.MOTION_EUCLIDEAN,(cv2.TERM_CRITERIA_COUNT|cv2.TERM_CRITERIA_EPS,100,1e-6),inputMask=mask)
    if score<.65: raise ValueError('Alignment confidence too low')
    m[:,2]/=scale
    out=cv2.warpAffine(a,m,(ref.shape[1],ref.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT,borderValue=float('nan'))
    return out

def merge_tile(frames,ev,threshold=.04):
    x=np.stack(frames); factors=np.exp2(np.asarray(ev,dtype=np.float32))[:,None,None,None]; r=x/factors
    valid=np.isfinite(r).all(axis=-1,keepdims=True)
    if len(set(ev))==1:
        center=np.nanmedian(r,axis=0); ok=np.max(np.abs(r-center),axis=-1,keepdims=True)<=threshold
        w=valid & ok
    else:
        # Favor well-exposed samples; reject disagreement with reference only where both are usable.
        w=np.where(valid,np.maximum(0,1-2*np.abs(x-.5)).min(axis=-1,keepdims=True),0)
        ref=r[0]; usable=(x[0].min(axis=-1,keepdims=True)>.02)&(x[0].max(axis=-1,keepdims=True)<.95)
        disagree=np.max(np.abs(r-ref),axis=-1,keepdims=True)>threshold
        w=np.where(usable & disagree,0,w)
    den=w.sum(axis=0); num=(np.nan_to_num(r)*w).sum(axis=0)
    return np.divide(num,den,out=np.nan_to_num(r[0]).copy(),where=den>0)

def run(paths,output,ev=None,upscale=1,tile=128):
    ev=list(ev or [0]*len(paths))
    if not paths or len(ev)!=len(paths) or not np.isfinite(ev).all() or max(map(abs,ev))>8: raise ValueError('Invalid inputs or EV offsets')
    if upscale not in (1,2) or tile<1: raise ValueError('Invalid scale or tile')
    import tempfile, pathlib
    if pathlib.Path(output).exists() or any(pathlib.Path(output).resolve()==pathlib.Path(p).resolve() for p in paths): raise ValueError("Output must be a new file")
    with tempfile.TemporaryDirectory() as tmp:
        scores=[sharpness(read(p)) for p in paths]; best=max(range(len(paths)),key=lambda i:scores[i]); order=[best]+[i for i in range(len(paths)) if i!=best]; ref=read(paths[best]); maps=[]; accepted=[]
        for i in order:
            try: a=ref if i==best else align(ref,read(paths[i]))
            except (ValueError,cv2.error) as e: print('Rejected',paths[i],str(e)); continue
            p=pathlib.Path(tmp)/f'{i}.npy'; np.save(p,a); maps.append(np.load(p,mmap_mode='r')); accepted.append(ev[i]); del a
        out=np.empty_like(ref)
        for y in range(0,ref.shape[0],tile): out[y:y+tile]=merge_tile([a[y:y+tile] for a in maps],accepted)
        if upscale==2: out=cv2.resize(out,None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
        if len(set(accepted))>1: tifffile.imwrite(output,out.astype(np.float32),photometric='rgb')
        else: tifffile.imwrite(output,np.round(np.clip(out,0,1)*65535).astype(np.uint16),photometric='rgb')
        print('Accepted',len(maps),'of',len(paths),'Reference:',paths[best])

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('inputs',nargs='+'); p.add_argument('-o','--output',required=True); p.add_argument('--ev',nargs='+',type=float); p.add_argument('--upscale',type=int,choices=[1,2],default=1); a=p.parse_args(); run(a.inputs,a.output,a.ev,a.upscale)
if __name__=='__main__': main()
