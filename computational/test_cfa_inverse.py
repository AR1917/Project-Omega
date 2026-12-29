import numpy as np

from cfa_inverse import observation, reconstruct


def test_forward_adjoint():
    rng = np.random.default_rng(42)
    plane = rng.normal(size=(13, 16))
    for kernel in ("bicubic", "bilinear"):
        forward, adjoint, valid = observation(plane.shape, (-.3, .65), kernel=kernel)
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


def test_fractional_shift_prevents_aliasing_regression():
    from benchmark_cfa_detail import capture, NOISE, WHITE, SHIFT
    from benchmark_cfa_registration import capture as smooth_capture

    detail_truth = capture((0, 0), (0, 0), None)
    detail_ref = capture((0, 0), (0, 0), 71)
    detail_src = capture(SHIFT, (0, 0), 72)
    detail_out = reconstruct((detail_ref, detail_src), ((0, 0), SHIFT), white=WHITE, noise_dn=NOISE)
    single_rms = float(np.sqrt(np.mean((detail_ref.astype(float) - detail_truth)**2)))
    inv_rms = float(np.sqrt(np.mean((detail_out - detail_truth)**2)))
    assert inv_rms <= single_rms + 0.05

    smooth_truth = smooth_capture((0, 0), (0, 0), None)
    smooth_ref = smooth_capture((0, 0), (0, 0), 71)
    smooth_src = smooth_capture(SHIFT, (0, 0), 72)
    smooth_out = reconstruct((smooth_ref, smooth_src), ((0, 0), SHIFT), white=WHITE, noise_dn=NOISE)
    smooth_single_rms = float(np.sqrt(np.mean((smooth_ref.astype(float) - smooth_truth)**2)))
    smooth_inv_rms = float(np.sqrt(np.mean((smooth_out - smooth_truth)**2)))
    assert smooth_inv_rms < smooth_single_rms - 0.5


def test_tiled_fractional_seams():
    from cfa_inverse import reconstruct_tiled
    rng = np.random.default_rng(471)
    frames = [np.rint(rng.normal(1200, 6, (300, 338))).astype(np.uint16) for _ in range(2)]
    shifts = [(0, 0), (-1.25, 3.75)]
    full = reconstruct(frames, shifts, white=4000, noise_dn=6)
    tiled = reconstruct_tiled(frames, shifts, white=4000, noise_dn=6, tile_size=160)
    np.testing.assert_allclose(tiled, full, rtol=0, atol=1e-5)
