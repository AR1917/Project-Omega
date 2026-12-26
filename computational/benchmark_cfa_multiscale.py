"""Held-out noise and motion ablations for experimental low-band fusion."""
import json
import time

import numpy as np

from benchmark_cfa_detail import capture, metrics, NOISE, WHITE, SHIFT
from cfa_multiscale import fuse_low_band
from cfa_translation import fuse


def _rms(image, truth):
    return float(np.sqrt(np.mean((image.astype(float)-truth.astype(float))**2)))


def run():
    truth = capture()
    cases = []
    for seed in (107, 223, 409, 601, 809):
        reference = capture(seed=seed)
        source = capture(shift=SHIFT, seed=seed+1)
        start = time.perf_counter()
        candidate, confidence = fuse_low_band(reference, source, SHIFT, noise_dn=NOISE, white=WHITE)
        duration = time.perf_counter()-start
        conservative, support = fuse(reference, source, SHIFT, noise_dn=NOISE, white=WHITE)
        a, b = metrics(reference, truth), metrics(candidate, truth)
        cases.append({"seed": seed, "single_rms_dn": _rms(reference, truth),
                      "conservative_rms_dn": _rms(conservative, truth),
                      "low_band_rms_dn": _rms(candidate, truth),
                      "single_mtf50": a["edge"]["mtf50"],
                      "low_band_mtf50": b["edge"]["mtf50"],
                      "single_false_chroma_rms_dn": a["false_chroma_rms_dn"],
                      "low_band_false_chroma_rms_dn": b["false_chroma_rms_dn"],
                      "low_band_coverage": float((confidence > 0).mean()),
                      "conservative_coverage": float(support.mean()),
                      "seconds": duration})
    # Independent local motion, not a matched static burst in the center.
    reference = capture(seed=911)
    source = capture(shift=SHIFT, seed=912)
    source[120:200, 140:240] = np.minimum(source[120:200, 140:240].astype(np.int32)+700, WHITE-1).astype(np.uint16)
    output, confidence = fuse_low_band(reference, source, SHIFT, noise_dn=NOISE, white=WHITE)
    motion = np.s_[136:184, 156:224]
    return {"cases": cases, "motion": {
        "center_mean_source_weight": float(confidence[motion].mean()),
        "center_unchanged_fraction": float((output[motion] == reference[motion]).mean())}}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
