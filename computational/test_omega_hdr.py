import numpy as np

from omega_hdr import merge_radiance


def test_hdr_step_wedge_and_motion_do_not_invent_clipped_information():
    truth = np.array([[100,350,980,1500,3000,6000]],float)
    reference = np.minimum(truth,4095).astype(np.uint16)
    long = np.minimum(truth*2,4095).astype(np.uint16)
    short = np.minimum(truth*.5,4095).astype(np.uint16)
    moving = np.zeros(truth.shape,bool)
    moving[0,2] = True
    short[0,2] = 1500
    recovered,valid = merge_radiance([reference,long,short],[1,2,.5],[4,4,4],white=4095,moving=moving)
    np.testing.assert_allclose(recovered,truth)
    assert valid.all()
    moving[0,-1] = True
    recovered,valid = merge_radiance([reference,long,short],[1,2,.5],[4,4,4],white=4095,moving=moving)
    assert not valid[0,-1] and recovered[0,-1]==4095


def test_bracket_advice_reports_color_clipping_and_respects_motion_budget():
    from omega_hdr import advise_bracket
    a = np.full((16,16),520,np.uint16)
    a[::2,::2] = 4095
    advice = advise_bracket(a,1/160,1/160,white=4095,black=512)
    assert advice["phase_clipping"] == [1.,0.,0.,0.]
    assert advice["candidates_s"] == [1/640,1/160]
    assert advice["highlight_probe_required"] and advice["shadow_limited_by_motion"]
