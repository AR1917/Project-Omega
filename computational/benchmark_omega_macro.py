"""Compare a guarded macro composite with the reference and a temporal mean."""
import json
import cv2
import numpy as np

from omega_macro import composite_macro, plan_bracket, check_coverage


def run():
    y,x = np.indices((100,128))
    target = np.repeat((1000+125*np.sin(.9*x+.16*y))[...,None],3,axis=2)
    blurred = cv2.GaussianBlur(target,(0,0),3.)
    reference = np.where((x<64)[...,None],target,blurred)
    source = np.where((x>=64)[...,None],target,blurred)
    support = np.ones((2,*x.shape),bool)
    excluded = np.s_[35:52,88:110]
    support[1][excluded] = False
    source[excluded] += 250
    out,report = composite_macro([reference,source],[1,1],support,noise_dn=2,white=4095)
    optics = dict(focal_mm=50,aperture=5.6,coc_mm=.015)
    positions = plan_bracket(.42,.46,**optics)["frames_m"]
    def rms(a):
        return float(np.sqrt(np.mean((a-target)**2)))
    return dict(reference_dn=rms(reference),simple_mean_dn=rms((reference+source)/2),
                guarded_dn=rms(out), accepted_fraction=float(report["source_changed"].mean()),
                excluded_pixels_changed=int(np.any(out[excluded]!=reference[excluded],axis=2).sum()),
                manual_plan_frames=len(positions),
                modeled_plan_coverage=check_coverage(.42,.46,positions,**optics)["modeled_covered"])


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
