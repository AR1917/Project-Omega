"""Manual focus capture planning and conservative offline macro compositing."""
import argparse
import json
import cv2
import numpy as np

if __package__:
    from .handheld_readiness import focus_plane_map
else:
    from handheld_readiness import focus_plane_map


def _inputs(near_m, far_m, focal_mm, aperture, coc_mm):
    if (not np.isfinite([near_m,far_m,focal_mm,aperture,coc_mm]).all()
            or not 0<focal_mm/1000<near_m<=far_m or min(aperture,coc_mm)<=0):
        raise ValueError("Expected finite subject range beyond the focal length")


def _interval(focus_d, focal_mm, aperture, coc_mm):
    radius = 1000*aperture*coc_mm/focal_mm**2*(1-focal_mm*focus_d/1000)
    return focus_d-radius,focus_d+radius


def plan_bracket(near_m, far_m, *, focal_mm, aperture, coc_mm, overlap=.35, max_frames=48):
    """Compute near-to-far manual steps using guaranteed thin-lens diopter overlap."""
    _inputs(near_m,far_m,focal_mm,aperture,coc_mm)
    if not 0<overlap<1 or type(max_frames) is not int or not 1<=max_frames<=256:
        raise ValueError("Invalid overlap or frame budget")
    near_d,far_d = 1/near_m,1/far_m
    lo,hi = _interval(near_d,focal_mm,aperture,coc_mm)
    step = (hi-lo)*(1-overlap)
    # Enforce the minimum overlap with the smallest DOF, at the near endpoint.
    intervals = (near_d-far_d)/step
    if not np.isfinite(intervals) or intervals>max_frames-1:
        return dict(status="frame_budget_exceeded",frames_m=[])
    count = int(np.ceil(intervals))+1
    focus = np.linspace(near_d,far_d,count)
    return dict(status="manual_plan",frames_m=(1/focus).tolist(),
                max_magnification=focal_mm/(1000*near_m-focal_mm),
                model="thin_lens",step_directions="near_to_far")


def check_coverage(near_m, far_m, measured_m, *, focal_mm, aperture, coc_mm):
    """Report modeled coverage only for measured positions, including gaps/stalls."""
    _inputs(near_m,far_m,focal_mm,aperture,coc_mm)
    focus = np.asarray(measured_m,float)
    if (focus.ndim!=1 or not len(focus) or not np.isfinite(focus).all()
            or (focus<=focal_mm/1000).any()):
        raise ValueError("Expected measured focus distances")
    lo,hi = 1/far_m,1/near_m
    gaps = []
    cursor = lo
    intervals = sorted(_interval(1/d,focal_mm,aperture,coc_mm) for d in focus)
    for left,right in intervals:
        if left>hi or right<lo:
            continue
        if left>cursor:
            gaps.append([cursor,min(left,hi)])
        cursor = max(cursor,min(right,hi))
    if cursor<hi:
        gaps.append([cursor,hi])
    stalls = np.flatnonzero(np.diff(focus)<=1e-6)+1
    return dict(modeled_covered=not gaps, gaps_diopters=gaps,
                stalled_or_reversed_steps=stalls.tolist())


def composite_macro(frames, exposure, support, *, noise_dn, white, boundary=3):
    """Compose aligned RGB using confident focus labels, preserving the anchor at boundaries."""
    data = np.asarray(frames,float)
    if (data.ndim!=4 or data.shape[-1]!=3 or not np.isfinite(data).all()
            or data.min()<0 or data.max()>white or type(boundary) is not int or not 1<=boundary<=12):
        raise ValueError("Expected aligned linear RGB frames and valid boundary radius")
    luma = data @ np.array([.2126,.7152,.0722])
    support = np.asarray(support)
    if support.shape!=luma.shape or support.dtype!=bool:
        raise ValueError("Expected Boolean geometry and motion support per frame")
    valid = support & (data.max(-1)<white)
    labels,margin = focus_plane_map(luma,exposure,valid,noise_dn=noise_dn,white=white)
    result = data[0].copy()
    accepted = np.zeros(luma.shape[1:],bool)
    kernel = np.ones((2*boundary+1,)*2,np.uint8)
    for i in range(1,len(data)):
        scaled = data[i]*(exposure[0]/exposure[i])
        mask = cv2.erode((labels==i).astype(np.uint8),kernel,
                         borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
        mask &= valid[i] & valid[0] & (scaled.max(-1)<white)
        result[mask] = scaled[mask]
        accepted |= mask
    return result,dict(labels=labels,margin=margin,source_changed=accepted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("near",type=float)
    parser.add_argument("far",type=float)
    parser.add_argument("--focal-mm",type=float,required=True)
    parser.add_argument("--aperture",type=float,required=True)
    parser.add_argument("--coc-mm",type=float,required=True)
    parser.add_argument("--max-frames",type=int,default=48)
    parser.add_argument("--measured",type=float,nargs="+")
    args = parser.parse_args()
    optics = dict(focal_mm=args.focal_mm,aperture=args.aperture,coc_mm=args.coc_mm)
    report = (check_coverage(args.near,args.far,args.measured,**optics) if args.measured is not None
              else plan_bracket(args.near,args.far,max_frames=args.max_frames,**optics))
    print(json.dumps(report,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
