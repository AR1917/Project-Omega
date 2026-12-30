import numpy as np

from omega_flash import blend_flash


def test_blend_uses_calibrated_channels_and_preserves_unsafe_ambient():
    ambient = np.full((32,40,3),500.)
    flash = np.full_like(ambient,650)
    flash[10,10,0] = 1000
    static = np.ones(ambient.shape[:2],bool)
    static[25,25] = False
    out,weights = blend_flash(ambient,flash,strength=np.full(static.shape,.5),
                              static=static,white=1000,flash_gain=(1,.8,1))
    np.testing.assert_array_equal(out[7,7],[575,510,575])
    assert (weights[8:13,8:13]==0).all()
    assert (weights[23:28,23:28]==0).all()
    np.testing.assert_array_equal(out[weights==0],ambient[weights==0])
