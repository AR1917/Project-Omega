"""Desktop equal-exposure stack with conservative motion rejection and support reporting."""
import hashlib
import json
from pathlib import Path
import numpy as np
import cv2
from reconstruction import translation, rgb
from stack import sharpness

def fuse(frames,threshold=.035):
    if not 2<=len(frames)<=8 or not 0<threshold<=.1: raise ValueError('Invalid stack settings')
    frames=[rgb(a) for a in frames]; ref=max(frames,key=sharpness); h,w=ref.shape[:2]; total=ref.copy(); support=np.ones((h,w),np.float32); accepted=1
    for a in frames:
        if a is ref: continue
        if a.shape!=ref.shape: raise ValueError('Dimensions differ')
        try: (dx,dy),conf=translation(ref,a)
        except ValueError: continue
        m=np.float32([[1,0,dx],[0,1,dy]]); aligned=cv2.warpAffine(a,m,(w,h),flags=cv2.INTER_LINEAR); valid=cv2.warpAffine(np.ones((h,w),np.uint8),m,(w,h),flags=cv2.INTER_NEAREST).astype(bool)
        diff=np.max(abs(aligned-ref),axis=2); ok=valid & (diff<=threshold); ok=cv2.erode(ok.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
        if ok.mean()<.5: continue
        weight=ok.astype(np.float32)*conf; total+=aligned*weight[...,None]; support+=weight; accepted+=1
    return total/support[...,None],support,accepted



def write_stack_manifest(path, sources, frame_order):
    """Record file hashes and reject duplicate or reversed capture ordinals."""
    sources = [Path(p) for p in sources]
    order = list(frame_order)
    if (len(sources) < 2 or len(sources) != len(order)
            or any(type(n) is not int or n < 0 for n in order)
            or any(a >= b for a,b in zip(order, order[1:]))):
        raise ValueError("Frame ordinals must increase strictly")

    def record():
        rows = []
        for source, number in zip(sources, order):
            with source.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            rows.append(dict(file=source.name, ordinal=number, sha256=digest))
        return rows

    rows = record()
    if len({r["sha256"] for r in rows}) != len(rows) or record() != rows:
        raise ValueError("Duplicated or changed source files")
    with Path(path).open("x") as stream:
        json.dump(dict(schema=1, frames=rows), stream, indent=2)
    return rows
