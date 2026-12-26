import numpy as np

from cfa_inverse import observation, reconstruct


def test_forward_adjoint():
    rng = np.random.default_rng(42)
    plane = rng.normal(size=(13, 16))
    forward, adjoint, valid = observation(plane.shape, (-.3, .65))
    samples = rng.normal(size=valid.sum())
    np.testing.assert_allclose(forward(plane) @ samples, np.sum(plane*adjoint(samples)))


def test_joint_inverse_unshifted_average_and_clipping():
    ref = np.full((12, 16), 500, np.uint16)
    src = np.full_like(ref, 504)
    ref[4, 4] = 4095
    src[5, 5] = 4095
    output = reconstruct((ref, src), ((0, 0), (0, 0)), white=4095, noise_dn=6)
    assert output[6, 6] == 502
    assert output[4, 4] == 4095
    assert output[5, 5] == 500
