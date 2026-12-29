"""Extract sensor-order RGGB mosaics and preserve auditable RAW provenance."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
import rawpy
import tifffile


if __package__:
    from .atomic_output import publish_directory
else:
    from atomic_output import publish_directory


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract(path, output):
    original = digest(path)
    with tifffile.TiffFile(path) as tif:
        tags = tif.pages[0].tags
        exif_tag = tags.get(34665)
        exif = exif_tag.value if exif_tag is not None and isinstance(exif_tag.value, dict) else {}
        orient_tag = tags.get(274)
        orientation = int(orient_tag.value) if orient_tag is not None else 1
        model_tag = tags.get(272)
        model = model_tag.value if model_tag is not None else ""
    with rawpy.imread(str(path)) as raw:
        top_m, left_m = int(raw.sizes.top_margin), int(raw.sizes.left_margin)
        vis_pattern = np.roll(raw.raw_pattern, shift=(-(top_m % 2), -(left_m % 2)), axis=(0, 1)).ravel()
        cfa_desc = bytes(raw.color_desc[i] for i in vis_pattern).decode("ascii")
        if model != "ILCE-7M2" or set(cfa_desc) != {"R", "G", "B"} or len(cfa_desc) != 4:
            raise ValueError("Expected ILCE-7M2 visible Bayer pattern")
        blacks = [int(raw.black_level_per_channel[i]) for i in vis_pattern]
        levels = raw.camera_white_level_per_channel
        whites = [int(levels[i] if levels is not None else raw.white_level) for i in vis_pattern]
        origin = [top_m, left_m]
        vis_origin = [top_m % 2, left_m % 2]
        mosaic = raw.raw_image_visible.copy()
        wb = np.asarray(raw.camera_whitebalance, float)
        wb = wb[vis_pattern].tolist() if wb.shape == (4,) and np.isfinite(wb).all() and min(wb)>0 else None
    limit = min(w-b for w, b in zip(whites, blacks))
    if limit <= 0:
        raise ValueError("Invalid sensor calibration")
    for index, black in enumerate(blacks):
        phase = mosaic[index//2::2, index%2::2]
        phase[:] = np.clip(phase.astype(np.int32)-black, 0, limit)
    tifffile.imwrite(output, mosaic, photometric="minisblack")
    if digest(path) != original:
        raise ValueError("RAW changed during extraction")

    def ratio(key, default=None):
        val = exif.get(key)
        if val is None:
            return default
        if isinstance(val, (tuple, list)) and len(val) == 2:
            a, b = val
            return (float(a) / float(b)) if b else default
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    return dict(file=output.name, sha256=digest(output), original=path.name,
                original_sha256=original, decoder=rawpy.__version__, libraw=rawpy.libraw_version,
                model=model, orientation=orientation, sensor_origin_yx=origin,
                cfa_pattern=cfa_desc, origin_yx=vis_origin, black_levels=[0]*4,
                white_balance_multipliers=wb,
                original_black=blacks, original_white=whites, white_level=limit,
                exposure_s=ratio("ExposureTime"), aperture=ratio("FNumber"),
                iso=exif.get("ISOSpeedRatings"), focal_mm=ratio("FocalLength"),
                lens=exif.get("LensModel"), captured=exif.get("DateTimeOriginal"))


def import_raw(paths, target):
    paths = list(paths)
    if len(paths) < 2:
        raise ValueError("Need at least two RAW frames")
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
        publish_directory(folder, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    if len(args.files) < 2:
        parser.error("Need at least two RAW frames")
    import_raw(args.files, args.target)
