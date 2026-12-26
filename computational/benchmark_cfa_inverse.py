"""Compare reconstruction paths on matched synthetic observations."""
import json

import numpy as np

from benchmark_cfa_detail import capture, edge_mtf, metrics, NOISE, WHITE, SHIFT
from benchmark_cfa_registration import capture as smooth_capture
from cfa_inverse import observation, reconstruct
from cfa_multiscale import fuse_low_band
from cfa_translation import fuse


def run():
    cases = []
    for name, sample in (("detail", capture), ("smooth", smooth_capture)):
        truth = sample((0, 0), (0, 0), None)
        for shift in ((0, 0), SHIFT):
            forward, _, valid = observation(truth[::2, ::2].shape, np.asarray(shift)/2)
            clean_source = sample(shift, (0, 0), None)
            mismatch = forward(truth[::2, ::2])-clean_source[::2, ::2][valid]
            for seed in (71, 223, 601):
                ref = sample((0, 0), (0, 0), seed)
                src = sample(shift, (0, 0), seed+1)
                options = dict(white=WHITE, noise_dn=NOISE)
                methods = {
                    "single": ref,
                    "conservative": fuse(ref, src, shift, **options)[0],
                    "low_band": fuse_low_band(ref, src, shift, **options)[0],
                    "inverse": reconstruct((ref, src), ((0, 0), shift), **options),
                }
                results = {}
                for method, image in methods.items():
                    error = image.astype(float)-truth
                    rms = float(np.sqrt(np.mean(error**2)))
                    result = {"rms_dn": rms, "normalized_rms": rms/WHITE,
                              "phase_rms_dn": [float(np.sqrt(np.mean(error[y::2, x::2]**2)))
                                               for y in range(2) for x in range(2)]}
                    if name == "detail":
                        result["mtf50"] = edge_mtf(image)["mtf50"]
                        result["false_chroma_rms_dn_rounded"] = metrics(
                            np.rint(image).astype(np.uint16), truth)["false_chroma_rms_dn"]
                    results[method] = result
                cases.append(dict(scene=name, shift_yx=shift, seed=seed,
                                  noiseless_red_forward_mismatch_dn=float(np.sqrt(np.mean(mismatch**2))),
                                  results=results))
    return {"cases": cases}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
