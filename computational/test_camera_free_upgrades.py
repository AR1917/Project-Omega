import json

import cv2
import numpy as np
import pytest
import tifffile

from detail import slanted_edge_mtf
from fidelity import delta_e2000
from integrated_quality import pareto_quality
from noise import fit_poisson_gaussian
from omega_calibrate import defect_map, profile
from omega_pipeline import load_verified_mosaics, run_mosaic_pipeline
from omega_pano import stitch_pair
from omega_studio import combine
from optics import brown_conrady_map, estimate_ca_scale
from precision_raw import shadow_precision
from verified_arw import digest


def test_dark_and_flat_fit():
    rng = np.random.default_rng(22)
    darks = rng.normal(512, 4, (7, 128, 128))
    flats = [(512 + s + rng.normal(0, np.sqrt(.45*s+16), (128,128)),
              512 + s + rng.normal(0, np.sqrt(.45*s+16), (128,128)))
             for s in (400, 1200, 2500, 3100)]
    fit = fit_poisson_gaussian(darks, flats, white=4095)
    assert fit["shot_gain"] == pytest.approx(.45, rel=.04)
    assert fit["read_dn"] == pytest.approx(4, rel=.04)
    assert fit["r2"] > .98
    images = np.full((3,24,32,3), 512, np.uint16)
    images[:,3,6,1] = 800
    fields = np.full_like(images, 2000)
    _, flat = profile(images, fields)
    assert defect_map(images, flat).sum() == 1


def test_color_and_mtf():
    # Published Sharma CIEDE2000 verification pair.
    assert delta_e2000([50,2.6772,-79.7751], [50,0,-82.7485]) == pytest.approx(2.0425, abs=5e-5)
    y,x = np.mgrid[:192,:192]-95.5
    scores = []
    for angle in (5.2, 84.8, 37.2):
        t = np.deg2rad(angle)
        image = np.tanh((x*np.cos(t)+y*np.sin(t))/1.7)
        scores.append(slanted_edge_mtf(image, {"edge":(95.5,95.5,angle)})["edge"]["mtf50"])
    assert np.ptp(scores) < .005
    before = dict(mtf50=scores[0], false_chroma_rms_dn=2, shadow_snr=4, clipped_samples=0)
    assert not pareto_quality(before, dict(before, shadow_snr=10, clipped_samples=1))["passed"]
    assert shadow_precision(np.array([[1],[2],[2]], np.uint16))["float64_max_dn"] == 0


def test_optical_identity_and_lateral_scale():
    coords = np.array([[x,y] for x in (-100,0,100) for y in (-100,0,100)])
    np.testing.assert_array_equal(brown_conrady_map(coords, 50, [[50,0,0,0,0,0]]), coords)
    assert estimate_ca_scale(coords, 1.01*coords, [0,0])["scale"] == pytest.approx(1.01)


def test_studio_exposure_and_confidence():
    a = np.full((130,32,3), 1000,np.uint16)
    b = np.full_like(a,2200)
    valid = np.ones(a.shape[:2],bool)
    defects = ~valid
    defects[15,3] = True
    result, score = combine([a,b], [valid,valid], "nd", [1,2],
                            defect_masks=[~valid,defects], return_confidence=True)
    assert (result[0] == 1050).all()
    assert (result[15,3] == 1000).all() and score[15,3] == .5


def test_pano_float_keeps_fractional_detail():
    rng = np.random.default_rng(720)
    image = cv2.GaussianBlur(rng.random((240,320,3), dtype=np.float32), (0,0), .85)
    shift = np.float32([[1,0,14],[0,1,4]])
    src = cv2.warpAffine(image, shift, (320,240))
    result, overlap, _ = stitch_pair(image, src, blend_levels=3)
    assert result.dtype == np.float32 and overlap.mean() > .75
    assert np.mean(np.abs(result-image)) < .05
    with pytest.raises(ValueError, match="overlap"):
        stitch_pair(image, src, min_overlap=1)


def test_bayer_manifest_and_crop_review(tmp_path):
    rng = np.random.default_rng(62)
    a = rng.integers(900, 1700, (96,128), dtype=np.uint16)
    paths = [tmp_path/"a.tiff",tmp_path/"b.tiff"]
    records = []
    for p, frame in zip(paths, (a,a+1)):
        tifffile.imwrite(p,frame)
        records.append(dict(file=p.name,sha256=digest(p),cfa_pattern="GBRG",origin_yx=[1,0],
                            black_levels=[0]*4,white_level=8000,exposure_s=.01,iso=100,aperture=4))
    manifest = tmp_path/"input.json"
    manifest.write_text(json.dumps(dict(schema=1,frames=records)))
    frames, meta = load_verified_mosaics(paths,manifest)
    report = run_mosaic_pipeline(frames,tmp_path/"out",white=8000,source_records=meta["frames"],
                                 solver_diagnostics=True,memory_budget_mib=128, export_variance=False)
    assert report["cfa_pattern"] == "GBRG" and report["tile_size"] >= 32
    assert (tmp_path/"out"/report["crop_review"]).is_file()
