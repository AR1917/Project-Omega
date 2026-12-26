#!/usr/bin/env python3
"""Read-only measurements on operator supplied ILCE-7M2 originals."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import rawpy


def analyze(path):
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with rawpy.imread(str(path)) as raw:
        data = raw.raw_image_visible
        rows = []
        for phase in range(4):
            samples = data[phase // 2::2, phase % 2::2].astype(np.int32)
            black = raw.black_level_per_channel[int(raw.raw_pattern[phase // 2, phase % 2])]
            white = raw.white_level
            levels = np.maximum(samples - black, 0)
            hist, _ = np.histogram(samples, bins=256, range=(0, 65536))
            horizontal = samples[:, 2:] - samples[:, :-2]
            vertical = samples[2:, :] - samples[:-2, :]
            rows.append(dict(phase=phase, black=black, count=int(samples.size),
                             at_or_below_black=int(np.count_nonzero(samples <= black)),
                             at_or_above_white=int(np.count_nonzero(samples >= white)),
                             percentiles_dn=np.percentile(samples, [0, 1, 50, 99, 100]).tolist(),
                             histogram_256=hist.tolist(),
                             edge_median_abs_dn=float(np.median(np.abs(horizontal[::16, ::16]))),
                             row_difference_mad_dn=float(np.median(np.abs(vertical[::16, ::16]))),
                             robust_shadow_noise_dn=float(np.median(np.abs(levels[::16, ::16] - np.median(levels[::16, ::16]))) * 1.4826)))
        result=dict(name=path.name, sha256=before, raw_size=[raw.sizes.raw_width, raw.sizes.raw_height],
                    decoded_size=[raw.sizes.width, raw.sizes.height], visible_size=[raw.sizes.crop_width, raw.sizes.crop_height],
                    orientation=raw.sizes.flip, cfa=raw.raw_pattern.tolist(), white=raw.white_level,
                    channels=rows)
    if hashlib.sha256(path.read_bytes()).hexdigest() != before:
        raise RuntimeError('Input changed while measuring')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', nargs='+', type=Path)
    args=parser.parse_args()
    print(json.dumps({'measurements':[analyze(p) for p in args.raw]},indent=2))


if __name__=='__main__':
    main()
