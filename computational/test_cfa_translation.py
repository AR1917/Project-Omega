import numpy as np
import pytest
from cfa_translation import fuse


@pytest.mark.parametrize("shift", [(0, 0), (1, 0), (0, -1), (1, 1), (2, -2),
                                  (.5, -.25), (1.25, -.5)])
@pytest.mark.parametrize("origin", [(0, 0), (1, 3)])
def test_independently_sampled_scene(shift, origin):
    rng = np.random.default_rng(24)
    def capture(offset, displacement):
        y, x = np.indices((96, 112))
        y, x = y + offset[0], x + offset[1]
        phase = (y % 2)*2 + x % 2
        return 2000 + 1000*phase + 2*(y-displacement[0]) + 3*(x-displacement[1])
    truth = capture((0, 0), (0, 0))
    reference = np.rint(truth+rng.normal(0, 12, truth.shape)).astype(np.uint16)
    other = np.rint(capture(origin, shift)+rng.normal(0, 12, truth.shape)).astype(np.uint16)
    result, support = fuse(reference, other, shift, noise_dn=12, white=16383, source_origin=origin)
    assert support.mean() > .85
    assert np.array_equal(result[~support], reference[~support])
    for phase in range(4):
        ix = np.s_[phase//2::2, phase%2::2]
        assert np.mean((result[ix]-truth[ix])**2) < .8*np.mean((reference[ix]-truth[ix])**2)


def test_motion_saturation_and_margin_fallback():
    reference = np.full((32, 32), 1000, np.uint16)
    other = reference.copy()
    other[14:18, 14:18] = 16383
    other[20:24, 20:24] = 4000
    output, support = fuse(reference, other, (1, 1), noise_dn=10, white=16383)
    assert np.array_equal(output, reference)
    assert not support[14:16, 14:16].any()
    assert not support[20:22, 20:22].any()
    assert not support[-1].any()
