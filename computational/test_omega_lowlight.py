import numpy as np
import pytest

from benchmark_omega_lowlight import run
from omega_lowlight import denoise_chroma


def test_chroma_improves_without_losing_luminance_or_protected_lights():
    evidence = run()
    assert evidence["denoised_chroma_rms_dn"] < .8*evidence["reference_chroma_rms_dn"]
    assert evidence["maximum_luminance_drift_dn"] < 1e-9
    assert evidence["protected_changes"] == 0


def test_clipped_and_shadow_pixels_are_preserved():
    a = np.full((12,12,3),128.)
    a[3,3,0] = 4095
    a[7,7] = 0
    out,changed = denoise_chroma(a,[32,17],white=4095)
    np.testing.assert_array_equal(out[[3,7],[3,7]],a[[3,7],[3,7]])
    assert not changed[3,3] and not changed[7,7]
    with pytest.raises(ValueError):
        denoise_chroma(a,[32,0],white=4095)
