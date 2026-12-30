import numpy as np

from omega_spectral import fuse_spectral


def test_spectral_unity_dc_and_no_cross_phase_mixing():
    y,x = np.indices((60,66))
    a = (1200+100*(2*(y%2)+x%2)).astype(np.uint16)
    frames = np.stack([a,a])
    out,_ = fuse_spectral(frames,[9,9],white=4095,support=np.ones_like(frames,bool))
    np.testing.assert_array_equal(out,a)


def test_spectral_noise_improves_and_motion_falls_back():
    rng = np.random.default_rng(367)
    a = np.rint(rng.normal(1800,8,(4,64,64))).astype(np.uint16)
    support = np.ones_like(a,bool)
    support[1:,46:54,46:54] = False
    a[1:,46:54,46:54] = 2500
    out,weights = fuse_spectral(a,[64]*4,white=4095,support=support)
    np.testing.assert_array_equal(out[46:54,46:54],a[0,46:54,46:54])
    assert (weights[46:54,46:54]==0).all()
    assert np.std(out[:12,:12]) < np.std(a[0,:12,:12])*.9
