"""Optional desktop focus + exposure fusion. Groups are prealigned linear RGB TIFFs or ARW files."""
import argparse,json,pathlib
import numpy as np
import tifffile
from stack import read,merge_tile
from focus_stack import fuse
from detail import refine

def combine(groups):
    if not groups: raise ValueError('No focus groups')
    merged=[]
    for frames,ev in groups:
        if not frames or len(frames)!=len(ev) or not np.isfinite(ev).all() or max(map(abs,ev))>8: raise ValueError('Invalid exposure group')
        shape=frames[0].shape
        if len(shape)!=3 or shape[-1]!=3 or any(a.shape!=shape or not np.isfinite(a).all() for a in frames): raise ValueError('Invalid frames')
        merged.append(merge_tile(frames,ev))
    return fuse(merged) if len(merged)>1 else merged[0]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest');p.add_argument('-o','--output',required=True);p.add_argument('--sharpen',type=float,default=0);a=p.parse_args()
    out=pathlib.Path(a.output)
    if out.exists(): raise ValueError('Output must be new')
    groups=json.loads(pathlib.Path(a.manifest).read_text())
    image=combine([([read(f) for f in g['files']],g['ev']) for g in groups])
    if a.sharpen: image=refine(image,a.sharpen)
    with out.open('xb') as f: tifffile.imwrite(f,image.astype(np.float32),photometric='rgb')
if __name__=='__main__': main()
