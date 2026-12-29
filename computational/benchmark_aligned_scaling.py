"""Aligned fine texture, 128x160 sensor samples, seeds 7100 through 7131."""
import json
import numpy as np

from benchmark_cfa_holdout import capture
from cfa_inverse import reconstruct


def run():
    truth = capture("fine_texture").astype(float)
    frames = [capture("fine_texture", seed=i+7100) for i in range(32)]
    rows = []
    for n in (1, 2, 4, 8, 16, 32):
        image = frames[0] if n == 1 else reconstruct(
            frames[:n], [(0, 0)]*n, white=16383, noise_dn=70, noise_model=(3, 2))
        rows.append(dict(frames=n, rms_dn=float(np.mean((image-truth)**2)**.5),
                         ideal_dn=None if n == 1 else rows[0]["rms_dn"]/n**.5,
                         contrast=float(np.mean((image-image.mean())*(truth-truth.mean()))/truth.var())))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
