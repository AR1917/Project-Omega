"""Extract sensor-order RGGB mosaics and preserve auditable RAW provenance."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
import rawpy
import tifffile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract(path, output):
    original = digest(path)
    with tifffile.TiffFile(path) as tif:
        tags = tif.pages[0].tags
        exif = tags[34665].value
        orientation = int(tags[274].value)
        model = tags[272].value
    with rawpy.imread(str(path)) as raw:
        pattern = raw.raw_pattern.ravel()
        if model != "ILCE-7M2" or bytes(raw.color_desc[i] for i in pattern) != b"RGGB":
            raise ValueError("Expected ILCE-7M2 visible RGGB")
        blacks = [int(raw.black_level_per_channel[i]) for i in pattern]
        levels = raw.camera_white_level_per_channel
        whites = [int(levels[i] if levels is not None else raw.white_level) for i in pattern]
        origin = [raw.sizes.top_margin, raw.sizes.left_margin]
        mosaic = raw.raw_image_visible.copy()
    limit = min(w-b for w, b in zip(whites, blacks))
    if limit <= 0:
        raise ValueError("Invalid sensor calibration")
    for index, black in enumerate(blacks):
        phase = mosaic[index//2::2, index%2::2]
        phase[:] = np.clip(phase.astype(np.int32)-black, 0, limit)
    tifffile.imwrite(output, mosaic, photometric="minisblack")
    if digest(path) != original:
        raise ValueError("RAW changed during extraction")
    def ratio(key):
        a, b = exif[key]
        return a/b
    return dict(file=output.name, sha256=digest(output), original=path.name,
                original_sha256=original, decoder=rawpy.__version__, libraw=rawpy.libraw_version,
                model=model, orientation=orientation, sensor_origin_yx=origin,
                cfa_pattern="RGGB", origin_yx=[0, 0], black_levels=[0]*4,
                original_black=blacks, original_white=whites, white_level=limit,
                exposure_s=ratio("ExposureTime"), aperture=ratio("FNumber"),
                iso=exif["ISOSpeedRatings"], focal_mm=ratio("FocalLength"),
                lens=exif.get("LensModel"), captured=exif.get("DateTimeOriginal"))


def import_raw(paths, target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        folder = Path(stage)/"import"
        folder.mkdir()
        records = [extract(p, folder/f"frame{i}.tiff") for i, p in enumerate(paths)]
        if len({r["original_sha256"] for r in records}) != len(records):
            raise ValueError("Duplicate RAW observation")
        (folder/"input.json").write_text(json.dumps(dict(schema=1, frames=records), indent=2)+"\n")
        folder.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    import_raw(args.files, args.target)
