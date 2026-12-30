"""Compare two bounded methods on an edge and known directional texture."""
import json
import cv2
import numpy as np

from omega_motion_blur import restore_patch, trajectory_psf


def run():
    y,x = np.indices((112,144))
    psf = trajectory_psf([(0,-1),(0,0),(0,1)],[1,1,1])
    scenes = {"texture":.5+.22*np.sin(.67*x+.15*y), "edge":np.where(x>=72,.8,.15)}
    report = {}
    for name,scene in scenes.items():
        truth = np.repeat(scene[...,None],3,axis=-1)
        blurred = cv2.filter2D(truth,-1,psf)
        scores = {}
        for method in ("baseline","wiener","richardson_lucy"):
            estimate = blurred if method=="baseline" else restore_patch(
                blurred,psf,method=method,white=1)[0]
            scores[method] = dict(
                rms=float(np.sqrt(np.mean((estimate-truth)**2))),
                edge_excursion=float(max(0,estimate.max()-truth.max(),truth.min()-estimate.min())),
                boundary_change=float(np.max(abs(estimate[0]-blurred[0]))))
        report[name] = scores
    return report


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
