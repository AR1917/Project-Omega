"""Build a measured linear RGB dark and flat profile for sensor.calibrate."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

import numpy as np
import tifffile


def profile(darks, flats, *, white=16383):
    if white <= 0:
        raise ValueError("white must be positive")
    if min(len(darks), len(flats)) < 3:
        raise ValueError("Use at least three darks and three flats")
    shape = darks[0].shape
    if len(shape) != 3 or shape[-1] != 3 or any(
            a.dtype != np.uint16 or a.shape != shape for a in [*darks, *flats]):
        raise ValueError("Expected matched linear RGB uint16 frames")
    dark = np.median(darks, axis=0).astype(np.float32)
    flat = np.median(flats, axis=0).astype(np.float32) - dark
    if flat.min() <= 0 or any(a.max() >= white for a in [*darks, *flats]):
        raise ValueError("Check flat illumination and clipping")
    return dark, flat


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dark", type=Path, nargs="+", required=True)
    parser.add_argument("--flat", type=Path, nargs="+", required=True)
    parser.add_argument("--settings", required=True, help="Lens, focal length, focus, aperture, ISO and shutter")
    parser.add_argument("--white", type=int, default=16383, help="Sensor white saturation code (default 16383 for 14-bit)")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Output already exists")
    paths = args.dark + args.flat
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    if len(set(hashes)) != len(paths):
        parser.error("Duplicate observations")
    dark, flat = profile(list(map(tifffile.imread, args.dark)), list(map(tifffile.imread, args.flat)), white=args.white)
    if hashes != [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]:
        parser.error("Input changed")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=args.output.parent,
            prefix=f".{args.output.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            tmp_path = Path(stream.name)
            np.savez_compressed(stream, dark=dark, flat=flat, settings=args.settings,
                                sha256=hashes, dark_count=len(args.dark), white=args.white, schema=1)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(tmp_path, args.output)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()
