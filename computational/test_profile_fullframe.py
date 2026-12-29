import numpy as np
import pytest

import cfa_inverse
from cfa_inverse import reconstruct
from profile_fullframe import profile, synthetic_frames


def _sample_frames():
    y, x = np.indices((64, 80))
    rng = np.random.default_rng(3)
    frames = []
    for dy, dx in ((0, 0), (1.25, -.5)):
        signal = 2000 + 300 * np.tanh((x - dx - .2 * (y - dy) - 24) / 2)
        frames.append(np.rint(signal + rng.normal(0, 4, signal.shape)).astype(np.uint16))
    return frames


def test_operator_cache_is_bit_identical_and_reduces_builds(monkeypatch):
    frames = _sample_frames()
    shifts = ((0, 0), (1.25, -.5))
    calls = []
    real = cfa_inverse._observation_with_footprint

    def counted(shape, shift, *, kernel="bicubic"):
        calls.append((shape, tuple(np.asarray(shift)), kernel))
        return real(shape, shift, kernel=kernel)

    monkeypatch.setattr(cfa_inverse, "_observation_with_footprint", counted)
    cached = reconstruct(frames, shifts, white=16383, noise_dn=6, iterations=4)
    # One unique operator shared by all four CFA phases when channel shifts are uniform.
    assert len(calls) == 1

    calls.clear()
    monkeypatch.setattr(cfa_inverse, "_observation_with_footprint", real)
    uncached = reconstruct(
        frames, shifts, white=16383, noise_dn=6, iterations=4,
        channel_shifts=((0, 0), (0, 0), (0, 0), (0, 0)),
    )
    np.testing.assert_array_equal(cached, uncached)


def test_operator_cache_respects_distinct_channel_shifts(monkeypatch):
    frames = _sample_frames()
    shifts = ((0, 0), (1.25, -.5))
    calls = []
    real = cfa_inverse._observation_with_footprint

    def counted(shape, shift, *, kernel="bicubic"):
        calls.append(tuple(np.asarray(shift)))
        return real(shape, shift, kernel=kernel)

    monkeypatch.setattr(cfa_inverse, "_observation_with_footprint", counted)
    reconstruct(
        frames, shifts, white=16383, noise_dn=6, iterations=2,
        channel_shifts=((0, 0), (.5, -.25), (-.5, .25), (0, 0)),
    )
    assert len(calls) == 4  # distinct per-phase offsets are never conflated


def test_tiled_operator_cache_is_bit_identical_and_reused(monkeypatch):
    from cfa_inverse import reconstruct_tiled

    frames = synthetic_frames(128, 192, [(0, 0), (1.25, -.5)], seed=3)
    shifts = ((0, 0), (1.25, -.5))
    calls = []
    real = cfa_inverse._observation_with_footprint

    def counted(shape, shift, *, kernel="bicubic"):
        calls.append((shape, tuple(np.asarray(shift)), kernel))
        return real(shape, shift, kernel=kernel)

    monkeypatch.setattr(cfa_inverse, "_observation_with_footprint", counted)
    cached = reconstruct_tiled(frames, shifts, white=16383, noise_dn=6,
                               iterations=2, tile_size=64)
    # Six tiles share only two distinct patch shapes; no-cache would build six.
    assert len(calls) < 6
    assert len(calls) == len(set(calls))

    real_reconstruct = cfa_inverse.reconstruct

    def per_tile_reconstruct(*args, **kwargs):
        kwargs["_operator_cache"] = {}
        return real_reconstruct(*args, **kwargs)

    monkeypatch.setattr(cfa_inverse, "reconstruct", per_tile_reconstruct)
    uncached = reconstruct_tiled(frames, shifts, white=16383, noise_dn=6,
                                 iterations=2, tile_size=64)
    np.testing.assert_array_equal(cached, uncached)


def test_profiler_reports_stages_and_seams():
    report = profile(64, 96, frames=2, iterations=2, mode="both", tile_size=32, seed=5)
    assert report["shape"] == [64, 96]
    assert report["seconds_generate"] >= 0
    assert report["seconds_reconstruct"] >= 0
    assert report["peak_rss_mb"] > 0
    assert report["output"]["finite"] is True
    assert report["max_abs_diff_dn"] >= 0
    assert report["rounded_differences"] >= 0
    with pytest.raises(ValueError):
        profile(63, 96)
    with pytest.raises(ValueError):
        profile(64, 96, frames=1)


def test_synthetic_frames_are_deterministic():
    first = synthetic_frames(64, 96, [(0, 0), (1.25, -.5)], seed=9)
    second = synthetic_frames(64, 96, [(0, 0), (1.25, -.5)], seed=9)
    for a, b in zip(first, second):
        np.testing.assert_array_equal(a, b)
        assert a.dtype == np.uint16
