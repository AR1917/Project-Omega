"""Opt-in capture diagnostics; no pixel edits or camera control."""
import argparse, json, math, time, tracemalloc
import numpy as np
import precision_raw as p
import optics


def motion_budget(displacement_px, interval_s, exposure_s, preview_width, native_width, uncertainty_px=0):
    """Constant-velocity estimate from measured preview displacement, not blur detection."""
    vals=[displacement_px,interval_s,exposure_s,preview_width,native_width,uncertainty_px]
    if not np.isfinite(vals).all() or min(displacement_px,uncertainty_px)<0 or min(interval_s,exposure_s,preview_width,native_width)<=0: raise ValueError('Invalid motion inputs')
    scale=native_width/preview_width*exposure_s/interval_s
    return dict(estimated_pixels=displacement_px*scale,upper_pixels=(displacement_px+uncertainty_px)*scale,assumption='constant velocity, matched field of view',automatic_control=False)


def focus_regions(rgb, shot, read_variance, grid=3):
    """Local green-channel gradient energy minus expected independent noise energy.
    Texture availability varies by region; not an absolute focus measurement.
    """
    a=p._linear(rgb)
    if not np.isfinite([shot,read_variance]).all() or min(shot,read_variance)<0 or type(grid)!=int or not 1<=grid<=9 or min(a.shape[:2])<grid*4: raise ValueError('Invalid focus inputs')
    out=[]
    for iy in range(grid):
        for ix in range(grid):
            r=a[iy*len(a)//grid:(iy+1)*len(a)//grid,ix*a.shape[1]//grid:(ix+1)*a.shape[1]//grid,1].astype(np.float64)
            v=shot*r+read_variance
            sums=[]
            for axis in (0,1):
                lo,hi=(v[:-1],v[1:]) if axis==0 else (v[:,:-1],v[:,1:])
                sums.append(float(np.mean(np.diff(r,axis=axis)**2-lo-hi)))
            out.append(dict(row=iy,column=ix,detail_energy=max(0.,sum(sums)/2),clipped_fraction=float(np.mean((r==0)|(r==1)))))
    return out


def aperture_options(focal_mm, focus_m, apertures, pitch_um=5.97, coc_pixels=2):
    """Thin-lens geometric DOF and diffraction estimates, not measured lens MTF."""
    if not np.isfinite([focal_mm,focus_m,pitch_um,coc_pixels]).all() or min(focal_mm,focus_m,pitch_um,coc_pixels)<=0 or focus_m*1000<=focal_mm: raise ValueError('Invalid geometry')
    s=focus_m*1000; c=pitch_um*coc_pixels/1000; out=[]
    for n in apertures:
        if not math.isfinite(n) or n<=0: raise ValueError('Invalid aperture')
        h=focal_mm**2/(n*c)+focal_mm
        near=(h-focal_mm)*s/(h+s-2*focal_mm); den=h-s
        out.append(dict(aperture=n,near_m=near/1000,far_m=(h-focal_mm)*s/den/1000 if den>0 else None,airy_diameter_pixels=optics.airy_pixels(n,pitch_um)))
    return out


def replay(source,record,backend=None):
    """Exact output and settings replay; fail on changed backend or source."""
    if record.get('schema')!=1: raise ValueError('Unknown record')
    a,fresh=p.develop_record(source,record['algorithm'],record['highlight'],record['space'],backend)
    if fresh!=record: raise ValueError('Development replay mismatch')
    return dict(exact=True,output_sha256=fresh['output_sha256'],backend_injected=backend is not None)


def benchmark(height=4000,width=6000,grid=3):
    """Synthetic full-resolution diagnostics; traced Python/NumPy allocations, not process RSS."""
    if type(height)!=int or type(width)!=int or min(height,width)<16 or height*width>25_000_000: raise ValueError('Invalid benchmark size')
    tracemalloc.start(); start=time.perf_counter()
    try:
        a=np.empty((height,width,3),np.float32)
        for y in range(0,height,64): a[y:y+64]=(.3+.1*np.sin(np.arange(width)*.4))[None,:,None]
        t=time.perf_counter(); result=focus_regions(a,0,0,grid); elapsed=time.perf_counter()-t
        _,peak=tracemalloc.get_traced_memory()
        return dict(shape=list(a.shape),synthetic=True,focus_seconds=elapsed,total_seconds=time.perf_counter()-start,traced_peak_bytes=peak,input_bytes=a.nbytes,regions=len(result))
    finally: tracemalloc.stop()

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__); cli.add_argument('--height',type=int,default=4000);cli.add_argument('--width',type=int,default=6000); args=cli.parse_args(); print(json.dumps(benchmark(args.height,args.width),indent=2))
