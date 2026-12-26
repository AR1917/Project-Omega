"""Run deterministic synthetic registration and fusion measurements."""
import json
import resource
import time

import numpy as np

from cfa_registration import fuse_automatic


def capture(shift, origin, seed, gain=1):
    y, x = np.indices((320, 416))
    y, x = y+origin[0], x+origin[1]
    phase = y%2*2+x%2
    y, x = y-shift[0], x-shift[1]
    # Analytic scene, independently sampled at each sensor location.
    scene = 3000 + 600*phase + 300*np.sin(.045*x+.00018*y*y)
    scene += 250*np.cos(.067*y+.00021*x*x) + 150*np.sin(.08*x+.09*y)
    for cy, cx in [(50,70),(91,201),(170,93),(230,310),(251,165),(290,380)]:
        scene += 350*np.exp(-((y-cy)**2+(x-cx)**2)/85)
    noise = np.random.default_rng(seed).normal(0, 6, scene.shape) if seed else 0
    return np.rint(scene*gain+noise).astype(np.uint16)



def main():
    cases = []
    for shift, origin in [((1.25,-.5),(0,0)), ((-2.5,3.25),(1,3)),
                          ((.25,.5),(0,0)), ((3.5,2.25),(2,1)), ((-1.75,-3.5),(3,2))]:
        truth = capture((0,0),(0,0),None).astype(float)
        reference = capture((0,0),(0,0),71)
        source = capture(shift,origin,72)
        start = time.perf_counter()
        output, mask, result = fuse_automatic(reference,source,white=16383,noise_dn=6,source_origin=origin)
        elapsed = time.perf_counter()-start
        def rms(image):
            error = image-truth
            return [float(np.sqrt(np.mean(error[y::2,x::2]**2))) for y in range(2) for x in range(2)]
        cases.append(dict(shift_yx=shift, source_origin=origin,
                          estimated_yx=result.shift if result else None,
                          error_px=float(np.linalg.norm(np.asarray(result.shift)-shift)) if result else None,
                          reference_phase_rms_dn=rms(reference), fused_phase_rms_dn=rms(output),
                          coverage=float(mask.mean()), seconds=elapsed))
    print(json.dumps(dict(cases=cases, linux_process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))


if __name__ == '__main__':
    main()
