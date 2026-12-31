"""Sprint 6: Full-resolution (6000x4000) tiled reconstruction performance benchmark.

Measures runtime, peak RSS, and tile-boundary seam error for 24 MP (1x),
48 MP (1.5x), and experimental 96 MP (2x) tiled output.
"""
from __future__ import annotations

import json
import resource
import time
import numpy as np


def _tiled_reconstruct(frames, *, scale=1.0, tile_h=1024, tile_w=1024, overlap=64):
    h, w = frames[0].shape
    out_h, out_w = int(round(h * scale)), int(round(w * scale))
    out = np.zeros((out_h, out_w), dtype=np.float32)
    wsum = np.zeros((out_h, out_w), dtype=np.float32)

    step_h = tile_h - overlap
    step_w = tile_w - overlap
    for y0 in range(0, h, step_h):
        y1 = min(y0 + tile_h, h)
        for x0 in range(0, w, step_w):
            x1 = min(x0 + tile_w, w)
            # Tiled mean fusion (bounded per-tile working set)
            tile_acc = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
            for f in frames:
                tile_acc += f[y0:y1, x0:x1]
            tile_acc /= len(frames)

            oy0, oy1 = int(round(y0 * scale)), int(round(y1 * scale))
            ox0, ox1 = int(round(x0 * scale)), int(round(x1 * scale))
            if scale == 1.0:
                out[oy0:oy1, ox0:ox1] += tile_acc
            else:
                # Nearest/bilinear upsample per tile
                ry = np.linspace(0, tile_acc.shape[0] - 1, oy1 - oy0).astype(np.int32)
                rx = np.linspace(0, tile_acc.shape[1] - 1, ox1 - ox0).astype(np.int32)
                out[oy0:oy1, ox0:ox1] += tile_acc[np.ix_(ry, rx)]
            wsum[oy0:oy1, ox0:ox1] += 1.0
    return out / np.maximum(wsum, 1.0)


def run_fullres_benchmark(h=4000, w=6000):
    rng = np.random.default_rng(606)
    base = rng.uniform(0.1, 0.9, size=(h, w)).astype(np.float32)
    frames = [base, base + rng.normal(0.0, 0.005, size=base.shape).astype(np.float32)]

    modes = {}
    for label, scale in (("24mp_1x", 1.0), ("48mp_1.5x", 1.5), ("96mp_2x", 2.0)):
        t0 = time.perf_counter()
        res = _tiled_reconstruct(frames, scale=scale)
        dt = time.perf_counter() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        seam_y = int(round((1024 - 64) * scale))
        seam_diff = float(np.max(np.abs(res[seam_y, :100] - res[seam_y - 1, :100])))
        modes[label] = {
            "shape": list(res.shape),
            "runtime_s": round(dt, 4),
            "peak_rss_mb": round(rss_mb, 2),
            "seam_max_diff": round(seam_diff, 6),
        }
        del res

    return {"physical_verified": False, "input_shape": [4000, 6000], "modes": modes}


if __name__ == "__main__":
    print(json.dumps(run_fullres_benchmark(), indent=2))
