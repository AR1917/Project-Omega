import numpy as np
import pytest

from benchmark_cfa_multiscale import run
from cfa_multiscale import fuse_low_band, fuse_low_band_burst


def test_held_out_detail_and_motion_quality_gate():
    report = run()
    for case in report["cases"]:
        assert case["low_band_rms_dn"] < case["single_rms_dn"]
        assert case["low_band_mtf50"] >= .95*case["single_mtf50"]
        assert case["low_band_false_chroma_rms_dn"] <= 1.01*case["single_false_chroma_rms_dn"]
    assert report["motion"]["center_mean_source_weight"] == 0
    assert report["motion"]["center_unchanged_fraction"] == 1


def test_bayer_phase_and_reference_fallback():
    reference = np.full((48, 64), 2000, np.uint16)
    source = reference.copy()
    source[16:32, 20:44] = 3000
    output, confidence = fuse_low_band(reference, source, (0, 0), noise_dn=6, white=4000)
    assert np.array_equal(output[confidence == 0], reference[confidence == 0])
    assert confidence.min() >= 0 and confidence.max() <= .5
    assert np.array_equal(output[19:29, 23:41], reference[19:29, 23:41])


@pytest.mark.parametrize("sigma", [0, -1, 9, float("nan")])
def test_invalid_filter_rejected(sigma):
    a = np.full((20, 20), 1000, np.uint16)
    with pytest.raises(ValueError):
        fuse_low_band(a, a, (0, 0), noise_dn=6, white=4000, sigma=sigma)


def test_saturated_reference_pixels_preserved():
    ref = np.full((48, 64), 2000, np.uint16)
    ref[16:32, 20:44] = 6500
    src = ref.copy()
    out, conf = fuse_low_band(ref, src, (0, 0), noise_dn=6, white=6500)
    assert np.array_equal(out[ref >= 6500], ref[ref >= 6500])
    assert np.array_equal(out[conf == 0], ref[conf == 0])

    out_b, contrib = fuse_low_band_burst((ref, src, src), ((0, 0), (0, 0), (0, 0)), noise_dn=6, white=6500)
    assert np.array_equal(out_b[ref >= 6500], ref[ref >= 6500])
    assert np.array_equal(out_b[contrib == 0], ref[contrib == 0])
