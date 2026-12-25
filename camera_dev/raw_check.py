#!/usr/bin/env python3
"""Compare original ARWs to LibRaw across the entire decoded sensor rectangle."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import rawpy

ROOT = Path(__file__).resolve().parents[1]
FIELD = re.compile(r"(\w+)=(\[[^\]]*\]|[^\s]+)")
COMPRESSION = {"uncompressed": "1", "compressed": "32767"}


class InputError(ValueError):
    pass


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(sample, directory, expected_firmware):
    path = (directory / sample["path"]).resolve(strict=True)
    source_hash = digest(path)
    if source_hash != sample["sha256"]:
        raise InputError(f"Source SHA-256 mismatch for {path.name}")

    result = subprocess.run(
        ["bash", str(ROOT / "camera_dev/raw_validate.sh"), str(path)],
        text=True, check=True, stdout=subprocess.PIPE,
    )
    java = dict(FIELD.findall(result.stdout.strip()))
    firmware = java["firmware"]
    if expected_firmware and firmware != expected_firmware:
        raise InputError(f"{path.name} reports firmware {firmware}, expected {expected_firmware}")
    if java["compression"] != COMPRESSION[sample["compression"]]:
        raise InputError(f"Unexpected compression in {path.name}")

    with rawpy.imread(str(path)) as raw:
        pixels = raw.raw_image_visible
        height, width = pixels.shape
        pattern = raw.raw_pattern.ravel()
        cfa = ["RGB".index(chr(raw.color_desc[index])) for index in pattern]
        black = [raw.black_level_per_channel[index] for index in pattern]
        camera_white = raw.camera_white_level_per_channel
        white = raw.white_level if camera_white is None else camera_white[pattern[0]]
        if camera_white is not None and any(camera_white[index] != white for index in pattern):
            raise ValueError(f"{path.name} has unequal camera white levels across channels")
        reference_hash = hashlib.sha256(pixels.astype("<u2", copy=False).tobytes()).hexdigest()
        expected = {
            "decoded_le16_sha256": reference_hash,
            "decoded": f"{width}x{height}",
            "cfa": cfa,
            "black": black,
            "white": white,
        }
    mismatches = [key for key, value in expected.items() if java.get(key) != str(value)]
    if mismatches:
        raise ValueError(f"{path.name} differs from LibRaw in {', '.join(mismatches)}")
    if java["source_sha256"] != source_hash or digest(path) != source_hash:
        raise ValueError(f"{path.name} changed during validation")

    return {
        "name": path.name,
        "source": sample.get("source"),
        "model": java["model"],
        "firmware_metadata": firmware,
        "compression": sample["compression"],
        "bits_per_sample": int(java["bits"]),
        "source_sha256": source_hash,
        "geometry": [width, height],
        "cfa": cfa,
        "black": black,
        "white": expected["white"],
        "pixels_compared": width * height,
        "decoded_le16_sha256": reference_hash,
    }


def validate(manifest, expected_firmware):
    record = json.loads(manifest.read_text())
    if record["model"] != "ILCE-7M2" or not str(record["provenance"]).strip():
        raise InputError("Supply ILCE-7M2 source provenance")
    samples = record["samples"]
    if {sample["compression"] for sample in samples} != set(COMPRESSION):
        raise InputError("Supply at least one compressed and one uncompressed original")
    if len({sample["sha256"] for sample in samples}) != len(samples):
        raise InputError("Samples must have distinct hashes")
    return {
        "manifest_sha256": digest(manifest),
        "provenance": record["provenance"],
        "provenance_independently_verified": False,
        "rawpy_version": rawpy.__version__,
        "libraw_version": rawpy.libraw_version,
        "required_firmware": expected_firmware,
        "samples": [compare(sample, manifest.parent, expected_firmware) for sample in samples],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--firmware", help="Require this firmware in the TIFF Software field")
    args = parser.parse_args()
    try:
        report = validate(args.manifest, args.firmware)
    except (InputError, KeyError, OSError, json.JSONDecodeError, TypeError) as error:
        parser.exit(2, f"RAW input rejected: {error}\n")
    except (ValueError, subprocess.CalledProcessError, rawpy.LibRawError) as error:
        parser.exit(1, f"RAW verification failed: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
