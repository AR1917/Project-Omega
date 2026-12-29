import hashlib
import math
import numpy as np
import pytest

from cfa_inverse import reconstruct
from cfa_registration import _full_green_bandpass
from omega_pipeline import run_mosaic_pipeline
from omega_studio import combine
from raw_wave2 import estimate_posterior_variance, suppress_ca_fringing, winsorized_mean_stack
from sensor import equalize_green_channels, suppress_banding


def test_omega_studio_partial_support_focus_and_trails():
    ref = np.full((32, 32, 3), 200.0, dtype=np.float32)
    src = np.full((32, 32, 3), 220.0, dtype=np.float32)
    m_ref = np.ones((32, 32), dtype=bool)
    m_src = np.ones((32, 32), dtype=bool)
    m_ref[:16, :16] = False  # reference unsupported in top-left quadrant
    out_focus = combine([ref, src], [m_ref, m_src], mode="focus")
    assert np.all(out_focus[:16, :16] > 150.0)  # finite neutral fallback, never black 0
    out_trails = combine([ref, src], [m_ref, m_src], mode="trails")
    assert np.all(out_trails[:16, :16] > 150.0)


def test_regression_gate_rejects_nan_and_short_phase():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "camera_dev"))
    from regression_gate import evaluate

    baseline = {
        "min_python_tests": 1,
        "cfa_inverse_cases": {
            "detail|shift=0,0|seed=71": {
                "max_rms_dn": 5.0,
                "max_phase_rms_dn": [5.0, 5.0, 5.0, 5.0],
            }
        },
    }
    bad_nan = {
        "cases": [{
            "scene": "detail", "shift_yx": [0, 0], "seed": 71,
            "results": {"inverse": {"rms_dn": float("nan"), "phase_rms_dn": [4.0, 4.0]}}
        }]
    }
    failures = evaluate(baseline, bad_nan, 10)
    assert any("non-finite" in f for f in failures)
    assert any("length mismatch" in f for f in failures)


def test_cfa_inverse_validation_highlight_knee_and_per_frame_defects():
    f0 = np.full((16, 16), 1000, dtype=np.uint16)
    f1 = np.full((16, 16), 1000, dtype=np.uint16)
    with pytest.raises(ValueError):
        reconstruct((f0, f1), ((0, 0), (0, 0)), white=4095, noise_dn=6, black_level=float("nan"))
    with pytest.raises(ValueError):
        reconstruct((f0, f1), ((0, 0), (0, 0)), white=4095, noise_dn=6, psf_sigma=float("nan"))

    # #4 highlight_knee samples shifted unclipped source
    ref = np.full((16, 16), 1000, dtype=np.uint16)
    src = np.full((16, 16), 1000, dtype=np.uint16)
    ref[4, 4] = 4095
    src[4, 6] = 2000  # shifted by (0, +2) -> ref[4, 4] maps to src[4, 6]
    out = reconstruct((ref, src), ((0, 0), (0, 2)), white=4095, noise_dn=6, highlight_knee=True)
    assert abs(out[4, 4] - 2000.0) < 1.0

    # #20 per-frame defect_mask masks frame[1] hot pixel without hurting frame[0]
    m0 = np.zeros_like(ref, dtype=bool)
    m1 = np.zeros_like(ref, dtype=bool)
    m1[6, 6] = True
    src_def = np.full((16, 16), 1004, dtype=np.uint16)
    src_def[6, 6] = 3900
    out_def = reconstruct((f0, src_def), ((0, 0), (0, 0)), white=4095, noise_dn=6, defect_mask=(m0, m1))
    assert out_def[6, 6] == 1000.0


def test_raw_wave2_and_sensor_hardening():
    f0 = np.full((8, 8), 1000, dtype=np.uint16)
    f1 = np.full((8, 8), 1000, dtype=np.uint16)
    f2 = np.full((8, 8), 2000, dtype=np.uint16)
    # #13 trim_ratio=0.0 must not trim
    mean_no_trim = winsorized_mean_stack((f0, f1, f2), trim_ratio=0.0, white=16383)
    assert abs(float(mean_no_trim[0, 0]) - 1333.0) <= 1.0
    # #13 all_clipped preserves white (not white - 1)
    sat = np.full((8, 8), 16383, dtype=np.uint16)
    assert winsorized_mean_stack((sat, sat, sat), white=16383)[0, 0] == 16383

    # #14 estimate_posterior_variance ignores saturated frame in variance
    s0 = np.full((8, 8), 1000, dtype=np.uint16)
    s1 = np.full((8, 8), 1000, dtype=np.uint16)
    s2 = np.full((8, 8), 16383, dtype=np.uint16)
    v = estimate_posterior_variance((s0, s1, s2), white=16383, noise_dn=6.0)
    assert float(v[0, 0]) == 0.0

    # #15 float32 linear [0, 1] RGB preserved without 8-bit quantization
    rgb_f = np.full((8, 8, 3), 0.2, dtype=np.float32)
    rgb_f[2, 2] = (0.9, 0.2, 0.9)
    defr = suppress_ca_fringing(rgb_f, strength=0.5)
    assert defr.dtype == np.float32 and 0.2 < defr[2, 2, 0] < 0.9

    # #16/#17 sensor.py preserves saturated pixels and validates axis
    with pytest.raises(ValueError):
        suppress_banding(f0, axis="diagonal")
    sat_m = np.full((8, 8), 16383, dtype=np.uint16)
    assert suppress_banding(sat_m, white=16383)[0, 0] == 16383
    assert equalize_green_channels(sat_m, white=16383, origin=(0, 1))[0, 0] == 16383


def test_tier2_validation_and_contracts(tmp_path):
    from cfa_inverse import reconstruct
    from cfa_registration import estimate_translation_pyramid
    from omega_calibrate import profile
    import omega_studio
    import tifffile

    f0 = np.full((32, 32), 500, dtype=np.uint16)
    f1 = np.full((32, 32), 500, dtype=np.uint16)

    # #21 channel_shifts and iterations validation
    with pytest.raises(ValueError):
        reconstruct([f0, f1], [(0, 0), (0, 0)], white=16383, noise_dn=4.0, iterations=0)
    with pytest.raises(ValueError):
        reconstruct([f0, f1], [(0, 0), (0, 0)], white=16383, noise_dn=4.0, channel_shifts=[(0, 0), (0, np.nan), (0, 0), (0, 0)])
    with pytest.raises(ValueError):
        reconstruct([f0, f1], [(0, 0), (0, 0)], white=16383, noise_dn=4.0, channel_shifts=[(0, 0)])

    # #22 pyramid registration parameter validation
    m = np.full((64, 64), 500, dtype=np.uint16)
    with pytest.raises(ValueError):
        estimate_translation_pyramid(m, m, white=16383, levels=0)
    with pytest.raises(ValueError):
        estimate_translation_pyramid(m, m, white=16383, noise_dn=float("nan"))
    with pytest.raises(ValueError):
        estimate_translation_pyramid(m, m, white=16383, max_shift=-1)

    # #25 omega_calibrate 14-bit clipping detection at 16383
    darks = [np.full((8, 8, 3), 100, dtype=np.uint16) for _ in range(3)]
    flats_ok = [np.full((8, 8, 3), 2000, dtype=np.uint16) for _ in range(3)]
    flats_clip = [np.full((8, 8, 3), 16383, dtype=np.uint16) for _ in range(3)]
    profile(darks, flats_ok, white=16383)
    with pytest.raises(ValueError):
        profile(darks, flats_clip, white=16383)

    # #26 omega_studio transform validation (mirror flip, ill-conditioned, perspective zero-cross)
    with pytest.raises(ValueError):
        omega_studio._validate_transform(np.diag([-1.0, 1.0, 1.0]), (100, 100), (100, 100))
    with pytest.raises(ValueError):
        omega_studio._validate_transform(np.array([[1.0, 0.0, 0.0], [0.0, 1e-6, 0.0], [0.0, 0.0, 1.0]]), (100, 100), (100, 100))
    with pytest.raises(ValueError):
        omega_studio._validate_transform(np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, -0.05, 1.0]]), (100, 100), (100, 100))

    # #28 float32 result.tiff round-trip in omega_studio.read()
    fp = tmp_path / "result.tiff"
    arr = np.full((16, 16, 3), 1234.5, dtype=np.float32)
    tifffile.imwrite(fp, arr, photometric="rgb")
    loaded = omega_studio.read(fp)
    assert loaded.dtype == np.float32 and np.allclose(loaded, arr)

    # #29 package imports for pyproject.toml entry points
    import computational.omega_pipeline
    import computational.omega_pano
    assert callable(computational.omega_pipeline.main)
    assert callable(computational.omega_pano.main)


def test_tier3_verification_and_health(tmp_path):
    from verified_arw import import_raw
    from repo_health import snapshot

    # #33 import_raw requires >= 2 frames
    with pytest.raises(ValueError):
        import_raw([tmp_path / "single.ARW"], tmp_path / "out")

    # #39 repo_health.snapshot reports raw_fixture_verification, evidence_files, and history
    snap = snapshot()
    assert "raw_fixture_verification" in snap
    assert snap["evidence_files"] > 0
    assert snap["benchmark_history_records"] > 0


def test_repo_health_tolerates_non_git_snapshot(tmp_path):
    from repo_health import snapshot

    (tmp_path / "camera_dev").mkdir()
    (tmp_path / "camera_dev" / "quality_baseline.json").write_text("{}")
    (tmp_path / "CAPABILITY_REGISTRY.json").write_text("{}")
    snap = snapshot(tmp_path)
    assert snap["head"] == "unknown"
    assert snap["branch"] == "unknown"
    assert snap["raw_fixture_verification"]["manifest_present"] is False
    assert snap["evidence_files"] == 0
    assert snap["benchmark_history_records"] == 0


