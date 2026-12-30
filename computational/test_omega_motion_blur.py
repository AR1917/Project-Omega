import cv2
import numpy as np

from omega_motion_blur import restore_patch, trajectory_psf


def test_motion_trajectory_and_restoration_on_known_texture():
    x = np.indices((80,96))[1]
    truth = np.repeat((.5+.24*np.sin(.67*x))[...,None],3,axis=-1)
    psf = trajectory_psf([(0,-1),(0,0),(0,1)],[1,1,1])
    np.testing.assert_allclose(psf.sum(),1)
    blurred = cv2.filter2D(truth,-1,psf)
    for method in ("wiener","richardson_lucy"):
        result,report = restore_patch(blurred,psf,method=method,white=1)
        assert report["applied"]
        assert np.mean((result-truth)**2) < np.mean((blurred-truth)**2)
        np.testing.assert_array_equal(result[0],blurred[0])


def test_clipped_patch_is_left_unchanged():
    img = np.full((32,32,3),.4)
    img[12,12]=1
    psf = trajectory_psf([(0,-1),(0,1)],[1,1])
    output,report = restore_patch(img,psf,white=1)
    assert report["reason"]=="clipped_patch"
    np.testing.assert_array_equal(output,img)


def test_shake_prediction_uses_timing_scale_and_excludes_subject():
    from omega_motion_blur import preview_shake
    rng = np.random.default_rng(312)
    ref = cv2.GaussianBlur(rng.integers(0,256,(160,176),dtype=np.uint8),(5,5),.9)
    moved = cv2.warpAffine(ref,np.float32([[1,0,2],[0,1,-1]]),(176,160))
    mask = np.ones(ref.shape,bool)
    mask[55:100,55:120]=False
    moved[55:100,55:120]=240
    opts=dict(background=mask,sample_s=.04,age_s=.01,exposure_s=.01,sensor_per_preview=(2,2))
    report = preview_shake(ref,moved,**opts)
    assert report["state"]=="motion_warning"
    np.testing.assert_allclose(report["sensor_velocity_yx"],[-50,100],atol=3)
    assert preview_shake(ref,moved,**dict(opts,age_s=.05))["state"]=="unknown"
    assert preview_shake(np.zeros_like(ref),np.zeros_like(ref),**opts)["state"]=="unknown"
