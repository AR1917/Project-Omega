import warnings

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


def test_hdr_uses_inferred_saturation_ceiling():
    ref = np.full((24, 24, 3), 16383, np.uint16)
    src = ref.copy()
    src[:8] = 9000      # 18,000 after exposure scaling
    src[8:16] = 8500    # 17,000 after exposure scaling
    ref[16:] = 1000
    src[16:] = 16383    # clipped source must not dominate the valid reference
    masks = [np.ones(ref.shape[:2], bool)] * 2
    result = combine([ref, src], masks, 'hdr', [1, .5])
    np.testing.assert_allclose(result[:8], 18000, atol=1e-3)
    np.testing.assert_allclose(result[8:16], 17000, atol=1e-3)
    np.testing.assert_allclose(result[16:], 1000, atol=1e-3)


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


def test_partial_and_empty_support_never_produce_nan():
    images = [np.full((290, 40, 3), v, np.uint16) for v in (100, 200, 300)]
    masks = [np.ones((290, 40), bool) for _ in images]
    for m in masks[1:]:
        m[:, :10] = False
    # Reference has its own excluded columns, and 0:5 has no support at all.
    masks[0][:, :5] = False
    for mode in ('focus', 'clean', 'nd', 'trails', 'hdr'):
        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)
            result = combine(images, masks, mode, [1, .5, 2] if mode == 'hdr' else None)
        assert np.isfinite(result).all()
        np.testing.assert_array_equal(result[:, :5], 100)
        assert (result[:, 10:] >= 0).all()


def test_reference_invalid_but_other_frames_valid_is_not_black():
    images = [np.full((290, 40, 3), v, np.uint16) for v in (100, 2000, 3000)]
    masks = [np.ones((290, 40), bool) for _ in images]
    masks[0][:, :10] = False   # reference unsupported in columns 0..9
    masks[1][:, :5] = False    # only frame 2 supports columns 0..4
    focus = combine(images, masks, 'focus')
    clean = combine(images, masks, 'clean')
    nd = combine(images, masks, 'nd')
    trails = combine(images, masks, 'trails')
    hdr = combine(images, masks, 'hdr', [1, .5, 2])
    # Columns 0..4: only frame 2 is valid; columns 5..9: frames 1 and 2.
    for result, col0, col7 in ((focus, 3000, 2500), (clean, 3000, 2500),
                               (nd, 3000, 2500), (trails, 3000, 3000)):
        np.testing.assert_array_equal(result[:, 0], col0)
        np.testing.assert_array_equal(result[:, 7], col7)
    assert (hdr[:, :10] > 0).all() and np.isfinite(hdr).all()
    # Columns >=10 keep the reference value in focus outside the eroded interior.
    np.testing.assert_array_equal(focus[:, 12], 100)


def test_combine_input_validation():
    images = [np.full((40, 40, 3), v, np.uint16) for v in (100, 200)]
    masks = [np.ones((40, 40), bool)] * 2
    with pytest.raises(ValueError):
        combine(images, [masks[0]], 'nd')
    with pytest.raises(ValueError):
        combine(images, [np.zeros((40, 40), np.uint8), masks[1]], 'nd')
    with pytest.raises(ValueError):
        combine([images[0], images[1][:, :20]], masks, 'nd')
    with pytest.raises(ValueError):
        combine(images, masks, 'unknown')


def test_profile_rejects_clipped_dark():
    from omega_calibrate import profile
    bias = np.full((20, 20, 3), 10, np.uint16)
    field = bias + np.arange(100, 120, dtype=np.uint16)[None, :, None]
    clipped = bias.copy()
    clipped[0, 0, 0] = 65535
    with pytest.raises(ValueError):
        profile([bias, bias, clipped], [field] * 3)


def test_nd_duration_weights_observed_time_and_marks_partial_support():
    a = np.full((160,40,3),1000,np.uint16)
    b = np.full_like(a,3000)
    valid = np.ones(a.shape[:2],bool)
    overlap = valid.copy()
    overlap[:,:10] = False
    image, confidence = combine([a,b],[valid,overlap],"nd",durations=[1,3],return_confidence=True)
    np.testing.assert_allclose(image[:,:10],1000,rtol=0,atol=.001)
    np.testing.assert_allclose(image[:,10:],2500,rtol=0,atol=.001)
    assert (confidence[:,:10] == .25).all() and (confidence[:,10:] == 1).all()
    with pytest.raises(ValueError,match="duration"):
        combine([a,b],[valid,valid],"focus",durations=[1,3])
