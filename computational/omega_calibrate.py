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


def defect_map(darks, corrected_flat):
    """Flag repeatable dark outliers or abnormally weak flat-field response."""
    stack = np.asarray(darks, np.float32)
    mean = stack.mean(axis=0)
    center = np.median(mean, axis=(0, 1))
    spread = 1.4826*np.median(np.abs(mean-center), axis=(0,1))
    threshold = center+6*np.maximum(spread, 1)
    hot = (np.sum(stack > threshold, axis=0) > len(stack)/2) & (mean > threshold)
    dead = corrected_flat < .25*np.median(corrected_flat, axis=(0,1))
    return np.any(hot | dead, axis=-1)


def capture_settings(path):
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        tag = page.tags.get(34665)
        exif = tag.value if tag is not None else {}
        if not isinstance(exif, dict):
            exif = {}
        values = []
        for name, code in (("ISOSpeedRatings", 34855), ("ExposureTime", 33434), ("FNumber", 33437)):
            top = page.tags.get(code)
            value = exif.get(name, top.value if top is not None else None)
            if isinstance(value, (tuple, list)) and len(value) == 2:
                value = value[0]/value[1] if value[1] else None
            values.append(None if value is None else float(value))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dark", type=Path, nargs="+", required=True)
    parser.add_argument("--flat", type=Path, nargs="+", required=True)
    parser.add_argument("--settings", required=True, help="Lens, focal length, focus, aperture, ISO and shutter")
    parser.add_argument("--white", type=int, default=16383, help="Sensor white saturation code (default 16383 for 14-bit)")
    parser.add_argument("--require-exif", action="store_true")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Output already exists")
    paths = args.dark + args.flat
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    if len(set(hashes)) != len(paths):
        parser.error("Duplicate observations")
    settings = list(map(capture_settings, paths))
    for field in zip(*settings):
        observed = [v for v in field if v is not None]
        if ((args.require_exif and len(observed) != len(field))
                or any(not np.isfinite(v) or v <= 0 for v in observed)
                or (observed and not np.allclose(observed, observed[0], rtol=1e-6, atol=0))):
            parser.error("Missing or incompatible ISO, shutter or aperture metadata")
    darks = list(map(tifffile.imread, args.dark))
    dark, flat = profile(darks, list(map(tifffile.imread, args.flat)), white=args.white)
    defects = defect_map(darks, flat)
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
                                sha256=hashes, dark_count=len(args.dark), white=args.white, schema=2,
                                defect_mask=defects, exif_checked=all(None not in row for row in settings))
            stream.flush()
            os.fsync(stream.fileno())
        os.link(tmp_path, args.output)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()


if __name__ == "__main__":
    main()
