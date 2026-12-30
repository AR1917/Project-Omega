"""Tests for computational/alpha_reference_selector.py (M001 reference implementation)."""
import hashlib
import numpy as np
import pytest

from alpha_reference_selector import (
    AlphaReferenceSelector,
    Frame,
    _make_burst,
    run_m001_acceptance,
)


def test_m001_acceptance_picks_sharp_anchor():
    assert run_m001_acceptance() is True


def test_m001_excludes_saturated_occluded_and_duplicates():
    frames = _make_burst()
    dup = Frame(
        index=99,
        data=frames[3].data.copy(),
        sha256=frames[3].sha256,
        exposure_ev=0.0,
        timestamp=9.0,
    )
    frames.append(dup)
    sel = AlphaReferenceSelector(noise_sigma=0.01)
    res = sel.select(frames, roi=(16, 80, 32, 96))
    assert res.chosen_index == 3
    by_idx = {s.index: s for s in res.ranked}
    assert not by_idx[5].eligible and any(r.code == "EXCLUDED_SATURATION" for r in by_idx[5].reasons)
    assert not by_idx[6].eligible and any(r.code == "EXCLUDED_OCCLUSION" for r in by_idx[6].reasons)
    assert not by_idx[99].eligible and any(r.code == "DUPLICATE_CAPTURE" for r in by_idx[99].reasons)
    assert res.manifest["physical_verified"] is False


def test_m001_non_contiguous_indices_and_manual_override():
    base = np.full((32, 32), 0.5, dtype=np.float32)
    base[:, 16:] = 0.8
    f_a = Frame(index=10, data=base, sha256=hashlib.sha256(b"a").hexdigest(), timestamp=0.0)
    f_b = Frame(index=42, data=base * 0.9, sha256=hashlib.sha256(b"b").hexdigest(), timestamp=1.0)
    sel = AlphaReferenceSelector(noise_sigma=0.01)
    res = sel.select([f_a, f_b], manual_override=42)
    assert res.chosen_index == 42


def test_m001_empty_rejected():
    with pytest.raises(ValueError):
        AlphaReferenceSelector().select([])
