import numpy as np
import pytest

from cfa_registration import estimate_translation, fuse_automatic


from benchmark_cfa_registration import capture


@pytest.mark.parametrize("shift,origin", [((1.25,-.5),(0,0)), ((-2.5,3.25),(1,3)),
                                         ((.25,.5),(0,0)), ((3.5,2.25),(2,1))])
def test_automatic_fusion(shift, origin):
    reference = capture((0,0),(0,0),24)
    source = capture(shift,origin,25)
    output, support, registration = fuse_automatic(reference,source,white=16383,noise_dn=6,source_origin=origin)
    assert registration is not None
    assert np.linalg.norm(np.array(registration.shift)-shift) < .25
    assert support.mean() > .25
    truth = capture((0,0),(0,0),None).astype(float)
    assert np.mean((output-truth)**2) < .98*np.mean((reference-truth)**2)
    assert np.array_equal(output[~support], reference[~support])


def test_flat_fallback():
    flat = np.full((200,200),1500,np.uint16)
    output, support, result = fuse_automatic(flat,flat,white=16383,noise_dn=6)
    assert result is None
    assert not support.any()
    assert np.array_equal(output,flat)


def test_gain_registration_only():
    a = capture((0,0),(0,0),3)
    b = capture((1.5,-1),(0,0),4,1.18)
    result = estimate_translation(a,b,white=16383,noise_dn=6)
    assert result is not None
    assert np.linalg.norm(np.array(result.shift)-[1.5,-1]) < .25
