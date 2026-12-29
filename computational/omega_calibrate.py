"""Build a measured linear RGB dark and flat profile for sensor.calibrate."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import tifffile


def profile(darks, flats):
    if min(len(darks), len(flats)) < 3:
        raise ValueError("Use at least three darks and three flats")
    shape = darks[0].shape
    if len(shape) != 3 or shape[-1] != 3 or any(
            a.dtype != np.uint16 or a.shape != shape for a in [*darks, *flats]):
        raise ValueError("Expected matched linear RGB uint16 frames")
    dark = np.median(darks, axis=0).astype(np.float32)
    flat = np.median(flats, axis=0).astype(np.float32)-dark
    if flat.min() <= 0 or any(a.max() == 65535 for a in [*darks, *flats]):
        raise ValueError("Check flat illumination and clipping")
    return dark, flat


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dark", type=Path, nargs="+", required=True)
    parser.add_argument("--flat", type=Path, nargs="+", required=True)
    parser.add_argument("--settings", required=True, help="Lens, focal length, focus, aperture, ISO and shutter")
    args = parser.parse_args()
    paths = args.dark + args.flat
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    if len(set(hashes)) != len(paths):
        parser.error("Duplicate observations")
    dark, flat = profile(list(map(tifffile.imread, args.dark)), list(map(tifffile.imread, args.flat)))
    if hashes != [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]:
        parser.error("Input changed")
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, dark=dark, flat=flat, settings=args.settings,
                            sha256=hashes, dark_count=len(args.dark), schema=1)
