"""Profile deterministic synthetic CFA reconstruction at configurable sizes.

The harness records wall time and cumulative peak RSS per stage. It does not
touch camera hardware or external RAW files; results are host-only evidence.
"""
import argparse
import json
import platform
import resource
import sys
import time

import numpy as np

from cfa_inverse import reconstruct, reconstruct_tiled


def synthetic_frames(height, width, shifts, *, seed=247, noise_dn=6.0):
    """Build deterministic synthetic Bayer mosaics matching the tile benchmark."""
    y, x = np.indices((height, width))
    rng = np.random.default_rng(seed)
    frames = []
    for dy, dx in shifts:
        signal = 2000 + 800 * np.tanh((x - dx - .2 * (y - dy) - 0.3 * width) / 2)
        signal += 140 * np.sin(.08 * (x - dx) + .13 * (y - dy))
        if dy:
            top, left = height // 3, (2 * width) // 3
            signal[top:top + max(1, height // 6), left:left + max(1, width // 8)] += 700
        frames.append(np.rint(signal + rng.normal(0, noise_dn, signal.shape)).astype(np.uint16))
    return frames


def _peak_rss_mb():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1048576.0 if sys.platform == "darwin" else 1024.0)


def profile(height, width, *, frames=3, shifts=None, iterations=16, kernel="bicubic",
            mode="full", tile_size=256, seed=247, noise_dn=6.0, white=16383):
    if height < 64 or width < 64 or height % 2 or width % 2:
        raise ValueError("height and width must be even integers >= 64")
    if frames < 2:
        raise ValueError("frames must be >= 2")
    if shifts is None:
        pool = [(0, 0), (1.25, -.5), (-.75, 2.5), (2.5, 1.5)]
        shifts = pool[:frames]
        if len(shifts) != frames:
            shifts = [(0, 0)] + [(float(i), -float(i) / 2) for i in range(1, frames)]
    shifts = [tuple(map(float, s)) for s in shifts]
    if len(shifts) != frames or shifts[0] != (0.0, 0.0):
        raise ValueError("Provide one shift per frame with the first at (0, 0)")

    report = {
        "profile": "fullframe-synthetic",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "shape": [height, width],
        "frames": frames,
        "shifts": shifts,
        "iterations": iterations,
        "kernel": kernel,
        "mode": mode,
        "tile_size": tile_size,
        "seed": seed,
        "noise_dn": noise_dn,
    }
    start = time.perf_counter()
    mosaics = synthetic_frames(height, width, shifts, seed=seed, noise_dn=noise_dn)
    report["seconds_generate"] = time.perf_counter() - start
    options = dict(white=white, noise_dn=noise_dn, iterations=iterations, kernel=kernel)

    start = time.perf_counter()
    if mode == "full":
        result = reconstruct(mosaics, shifts, **options)
        report["seconds_reconstruct"] = time.perf_counter() - start
    elif mode == "tiled":
        result = reconstruct_tiled(mosaics, shifts, tile_size=tile_size, **options)
        report["seconds_reconstruct"] = time.perf_counter() - start
    elif mode == "both":
        full = reconstruct(mosaics, shifts, **options)
        report["seconds_full"] = time.perf_counter() - start
        start_tiled = time.perf_counter()
        tiled = reconstruct_tiled(mosaics, shifts, tile_size=tile_size, **options)
        report["seconds_tiled"] = time.perf_counter() - start_tiled
        report["seconds_reconstruct"] = report["seconds_full"] + report["seconds_tiled"]
        error = np.abs(tiled - full)
        seam = np.zeros(error.shape, dtype=bool)
        for pos in range(tile_size, height, tile_size):
            seam |= np.abs(np.arange(height) - pos)[:, None] < 4
        for pos in range(tile_size, width, tile_size):
            seam |= np.abs(np.arange(width) - pos)[None, :] < 4
        report["max_abs_diff_dn"] = float(error.max())
        report["seam_max_dn"] = float(error[seam].max()) if seam.any() else 0.0
        report["rounded_differences"] = int((np.rint(tiled) != np.rint(full)).sum())
        result = tiled
    else:
        raise ValueError("mode must be full, tiled, or both")

    report["seconds_total"] = report["seconds_generate"] + report["seconds_reconstruct"]
    report["peak_rss_mb"] = _peak_rss_mb()
    report["output"] = {
        "shape": list(result.shape),
        "dtype": str(result.dtype),
        "finite": bool(np.isfinite(result).all()),
        "min_dn": float(result.min()),
        "max_dn": float(result.max()),
        "mean_dn": float(result.mean()),
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=768)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--frames", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=16)
    parser.add_argument("--kernel", default="bicubic", choices=("bilinear", "bicubic", "area"))
    parser.add_argument("--mode", default="full", choices=("full", "tiled", "both"))
    parser.add_argument("--tile-size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=247)
    parser.add_argument("--noise-dn", type=float, default=6.0)
    parser.add_argument("--white", type=int, default=16383)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    report = profile(
        args.height, args.width, frames=args.frames, iterations=args.iterations,
        kernel=args.kernel, mode=args.mode, tile_size=args.tile_size,
        seed=args.seed, noise_dn=args.noise_dn, white=args.white,
    )
    text = json.dumps(report, indent=2)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
