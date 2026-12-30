import numpy as np
import pytest

from omega_cfa_model import area_observer


@pytest.mark.parametrize("scale",[1.,np.sqrt(2),2.])
def test_fractional_origin_and_psf_have_true_transpose(scale):
    rng = np.random.default_rng(114)
    rgb = rng.normal(size=(28,30,3))
    f, adj, valid = area_observer((28,30),(12,12),scale=scale,origin_yx=(3,5),
                                  reference_origin_yx=(2,4), shift_yx=(.25,-.4),
                                  psf=[[0,.2,.8]])
    y = rng.normal(size=valid.sum())
    np.testing.assert_allclose(f(rgb)@y,np.sum(rgb*adj(y)),atol=1e-12)
    np.testing.assert_allclose(f(np.ones_like(rgb)),1,atol=1e-12)


def test_area_matches_independent_rectangle_channels():
    # A vertical edge traverses 1/4 of each affected source photosite.
    rgb = np.broadcast_to(np.array([2.,4.,8.]),(12,14,3)).copy()
    rgb[:,4:] *= 2
    f, _, valid = area_observer((12,14),(5,6),scale=1.,shift_yx=(0,.25))
    expected = np.zeros((5,6))
    for y,x in np.ndindex(expected.shape):
        factor = 1. if x < 3 else (1.25 if x==3 else 2.)
        expected[y,x] = factor*[2,4,8][y%2+x%2]
    np.testing.assert_allclose(f(rgb),expected[valid],atol=1e-12)


def test_patch_solver_reduces_residual_and_preserves_unsupported_coordinates():
    from omega_cfa_model import solve_patch
    f, adj, valid = area_observer((12,14),(5,6),scale=2.)
    reference = np.full((12,14,3),500.)
    data = np.full(valid.sum(),600.)
    weight = np.ones_like(data)
    weight[0] = 0
    data[0] = np.nan
    out, support = solve_patch(reference,[(f,adj,data,weight)])
    # Each observation averages four disjoint cells. At the minimizer,
    # .25*(value-600) + .05*(value-500) = 0.
    expected = (.25*600+.05*500)/(.25+.05)
    np.testing.assert_allclose(f(out)[1:],expected,atol=1e-9,rtol=0)
    weaker,_ = solve_patch(reference,[(f,adj,data,weight)],strength=.01)
    assert np.linalg.norm(f(weaker)[1:]-data[1:]) < .1*np.linalg.norm(f(reference)[1:]-data[1:])
    np.testing.assert_array_equal(out[support==0],reference[support==0])
