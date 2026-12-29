"""Independent analytic CFA scenes with pixel integration and shot/read noise."""
import json

import numpy as np

from cfa_inverse import reconstruct
from cfa_multiscale import fuse_low_band


SHAPE = (128, 160)
WHITE = 16383
SHIFT = (1.25, -0.5)


def scene(y, x, kind):
    if kind == "slanted_edge":
        signal = 2600 + 1100 * np.tanh((x - 0.21*y - 65.2) / 1.8)
    elif kind == "fine_texture":
        signal = 3000 + 260*np.sin(.55*x+.12*y)*np.sin(.17*x-.43*y)
    else:
        signal = 800 + 180*np.sin(.035*x+.027*y)
    return np.stack((signal*1.03, signal, signal*.97))


def capture(kind, shift=(0, 0), seed=None):
    y, x = np.indices(SHAPE, dtype=float)
    rgb = np.zeros((3, *SHAPE), float)
    # Four subpixel radiance samples approximate rectangular pixel integration.
    for dy in (-.25, .25):
        for dx in (-.25, .25):
            rgb += scene(y+dy-shift[0], x+dx-shift[1], kind)/4
    channel = np.where(y % 2 == 0, np.where(x % 2 == 0, 0, 1),
                       np.where(x % 2 == 0, 1, 2)).astype(int)
    signal = np.take_along_axis(rgb, channel[None], axis=0)[0]
    if seed is not None:
        rng = np.random.default_rng(seed)
        signal = rng.poisson(signal/2).astype(float)*2 + rng.normal(0, 3, SHAPE)
    return np.rint(np.clip(signal, 0, WHITE-1)).astype(np.uint16)


def run():
    cases = []
    for kind in ("slanted_edge", "fine_texture", "deep_shadow"):
        truth = capture(kind).astype(float)
        for seed in (191, 293, 397):
            reference = capture(kind, seed=seed)
            source = capture(kind, SHIFT, seed=seed+1)
            inverse = reconstruct((reference, source), ((0, 0), SHIFT),
                                  white=WHITE, noise_dn=70, noise_model=(3, 2))
            low_band, _ = fuse_low_band(reference, source, SHIFT,
                                        white=WHITE, noise_dn=70)
            def score(image):
                error = image.astype(float)-truth
                return dict(rms_dn=float(np.sqrt(np.mean(error**2))),
                            phase_rms_dn=[float(np.sqrt(np.mean(error[y::2, x::2]**2)))
                                          for y in range(2) for x in range(2)])
            cases.append(dict(scene=kind, seed=seed, shift_yx=SHIFT,
                              single=score(reference), inverse=score(inverse),
                              low_band=score(low_band)))
    return dict(model="four subpixel integration samples, Poisson gain 2 DN/equivalent count, read noise 3 DN",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
