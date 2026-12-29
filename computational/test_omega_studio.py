import numpy as np
import pytest

from omega_studio import combine, diversity


def test_modes_and_overlap():
    images = [np.full((290, 40, 3), v, np.uint16) for v in (100, 200, 300)]
    masks = [np.ones((290, 40), bool) for _ in images]
    for m in masks[1:]:
        m[:, :10] = False
    for mode, value in [('focus',100), ('clean',200), ('nd',200), ('trails',300)]:
        result = combine(images, masks, mode)
        assert (result[:,:10] == 100).all()
        assert (result[:,10:] == value).all()


def test_exposure_and_motion():
    ref = np.full((50, 50, 3), 1000, np.uint16)
    src = ref//2
    ref[:20] = 65535
    src[:20] = 40000
    src[30:] = 9000
    masks = [np.ones(ref.shape[:2], bool)]*2
    result = combine([ref, src], masks, 'hdr', [1, .5])
    assert (result[:20] == 80000).all()
    assert (result[20:] == 1000).all()
    with pytest.raises(ValueError):
        combine([ref, src], masks, 'hdr', [1, 0])


def test_phase_rank():
    assert diversity([(0,0)]*5)['rank'] == 1
    assert diversity([(0,0),(.5,0),(0,.5),(.5,.5)])['condition'] == pytest.approx(1)


def test_subpixel_recovery():
    from omega_studio import interleave_rgb
    y, x = np.indices((128, 160))
    truth = np.repeat((2000+800*np.sin(2.4*x+.2*y))[...,None], 3, axis=2)
    phases = [(0,0), (.5,0), (0,.5), (.5,.5)]
    frames = [truth[int(2*b)::2,int(2*a)::2] for a,b in phases]
    np.testing.assert_array_equal(interleave_rgb(frames, phases), truth)
    with pytest.raises(ValueError):
        interleave_rgb(frames, [(0,0)]*4)


def test_flat_calibration():
    from omega_calibrate import profile
    from sensor import calibrate
    bias = np.full((20,20,3), 10, np.uint16)
    field = bias + np.arange(100,120,dtype=np.uint16)[None,:,None]
    dark, flat = profile([bias]*3, [field]*3)
    np.testing.assert_allclose(calibrate(field, dark, flat), 109.5, atol=.001)
