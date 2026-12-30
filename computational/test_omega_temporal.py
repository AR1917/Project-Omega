import numpy as np

from omega_temporal import matched_stack, multiscale_update


def test_weighted_raw_stack_and_reference_fallback():
    a = np.full((16,16),1000,np.uint16)
    b = np.full_like(a,1005)
    b[0,0]=4095
    b[0,3]=1400
    motion = np.zeros_like(a,bool)
    motion[8,8]=1
    out,n_eff,var = matched_stack([a,b],[4,16],white=4095,motion=motion)
    assert out[4,4]==1001 and var[4,4]==3.2
    np.testing.assert_allclose(n_eff[4,4],25/17)
    assert out[0,0]==out[0,3]==out[8,9]==1000
    assert n_eff[8,9]==1


def test_phase_filter_rejects_motion_edges_without_leaking_across_channels():
    ref = np.full((32,32),1000,np.uint16)
    candidate = ref.astype(float)
    candidate[::2,::2] += 8
    support = np.ones_like(ref,bool)
    support[12,12] = False
    out, bands = multiscale_update(ref,candidate,support,[0,2],[1,1])
    assert out[12,12]==out[12,16]==1000
    assert out[24,24]==1008
    assert (out[1::2]==1000).all() and bands["high"]==0
