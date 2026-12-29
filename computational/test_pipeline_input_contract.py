import hashlib
import json

import numpy as np
import pytest
import tifffile

from omega_pipeline import load_verified_mosaics, run_mosaic_pipeline


def test_rejects_unsafe_mosaics_before_creating_output(tmp_path):
    good = np.full((64, 80), 2000, np.uint16)
    for bad in (good.astype(np.uint8), good.astype(float),
                np.dstack((good, good, good)), good[:-1]):
        destination = tmp_path / "processed"
        with pytest.raises(ValueError):
            run_mosaic_pipeline((good, bad), destination)
        assert not destination.exists()


def test_verified_tiff_manifest_rejects_tamper_and_capture_mismatch(tmp_path):
    paths = [tmp_path / "a.tiff", tmp_path / "b.tiff"]
    for path in paths:
        tifffile.imwrite(path, np.full((64, 80), 2000, np.uint16))
    records = [dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    cfa_pattern="RGGB", origin_yx=[0, 0], black_levels=[0, 0, 0, 0],
                    white_level=16383, exposure_s=0.01, iso=100, aperture=2.8)
               for path in paths]
    manifest = tmp_path / "input.json"
    manifest.write_text(json.dumps(dict(schema=1, frames=records)))
    frames, _ = load_verified_mosaics(paths, manifest)
    assert len(frames) == 2
    records[1]["aperture"] = 4.0
    manifest.write_text(json.dumps(dict(schema=1, frames=records)))
    with pytest.raises(ValueError, match="incompatible"):
        load_verified_mosaics(paths, manifest)
    records[1]["aperture"] = 2.8
    paths[1].write_bytes(paths[1].read_bytes() + b"tamper")
    manifest.write_text(json.dumps(dict(schema=1, frames=records)))
    with pytest.raises(ValueError, match="SHA-256"):
        load_verified_mosaics(paths, manifest)
