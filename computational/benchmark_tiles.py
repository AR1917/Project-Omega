"""Compare seams on a shifted scene, including a moving bright object."""
import json
import resource
import sys
import time

import numpy as np
from benchmark_cfa_detail import edge_mtf
from cfa_inverse import reconstruct, reconstruct_tiled
from raw_wave2 import estimate_posterior_variance


def _false_chroma_rms(mosaic):
    r = mosaic[0::2, 0::2].astype(float)
    g1 = mosaic[0::2, 1::2].astype(float)
    g2 = mosaic[1::2, 0::2].astype(float)
    b = mosaic[1::2, 1::2].astype(float)
    g = 0.5 * (g1 + g2)
    return float(np.sqrt(np.mean((r - g) ** 2 + (b - g) ** 2)))


def run(*, seed=247):
    y, x = np.indices((512, 768))
    shifts = [(0, 0), (1.25, -.5), (-.75, 2.5)]
    rng = np.random.default_rng(seed)
    frames = []
    for dy, dx in shifts:
        signal = 2000 + 800*np.tanh((x-dx-.2*(y-dy)-212)/2)
        signal += 140*np.sin(.08*(x-dx)+.13*(y-dy))
        if dy:
            signal[200:310, 450:550] += 700
        frames.append(np.rint(signal+rng.normal(0, 6, signal.shape)).astype(np.uint16))
    report = {"seed": int(seed)}
    def measure(name, fn):
        start = time.perf_counter()
        result = fn()
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report[name] = dict(seconds=time.perf_counter()-start,
                            cumulative_peak_mib=peak/(1048576 if sys.platform == 'darwin' else 1024))
        return result
    opts = dict(white=16383, noise_dn=6)
    measure("variance", lambda: estimate_posterior_variance(frames, **opts))
    tiles = measure("tiles", lambda: reconstruct_tiled(frames, shifts, tile_size=256, **opts))
    full = measure("full", lambda: reconstruct(frames, shifts, **opts))
    err = abs(tiles-full)
    seam = (abs(y-256)<4) | (abs(x-256)<4) | (abs(x-512)<4)
    report.update(
        max_dn=float(err.max()),
        seam_max_dn=float(err[seam].max()),
        seam_rms_dn=float(np.sqrt(np.mean(err[seam]**2))),
        mtf50_tiles=float(edge_mtf(tiles[:320, :416])["mtf50"]),
        mtf50_full=float(edge_mtf(full[:320, :416])["mtf50"]),
        false_chroma_diff_rms_dn=abs(_false_chroma_rms(tiles) - _false_chroma_rms(full)),
        rounded_differences=int((np.rint(tiles)!=np.rint(full)).sum()),
    )
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
