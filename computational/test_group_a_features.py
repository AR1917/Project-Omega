import numpy as np

import benchmark_cfa_suite
from cfa_inverse import reconstruct
from cfa_multiscale import adaptive_sigma_for_registration, fuse_low_band, fuse_low_band_burst


def test_cfa_inverse_extended_options():
    ref = np.full((24, 32), 1200, dtype=np.uint16)
    src = np.full_like(ref, 1208)
    defect = np.zeros_like(ref, dtype=bool)
    defect[6, 8] = True
    ref[6, 8] = 6000  # hot pixel
    ref[10, 12] = 4095  # clipped pixel
    src[10, 12] = 1210

    out = reconstruct(
        (ref, src), ((0, 0), (0, 0)),
        white=4095, noise_dn=6,
        robust="huber",
        noise_model=(4.0, 0.02),
        psf_sigma=0.35,
        cross_channel_weight=0.5,
        channel_shifts=((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),
        defect_mask=defect,
        black_level=(512.0, 512.0, 512.0, 512.0),
        highlight_knee=True,
    )
    assert out[6, 8] == 6000  # defect pixel untouched
    assert out[10, 12] < 4095  # highlight knee recovered from unclipped source
    assert abs(out[12, 14] - 1204.0) < 0.5  # clean interior averaged

    out_tukey = reconstruct((ref, src), ((0, 0), (0, 0)), white=4095, noise_dn=6, robust="tukey")
    assert out_tukey.shape == ref.shape


def test_multiscale_burst_adaptive_sigma_and_feather():
    rng = np.random.default_rng(7)
    base = np.full((48, 64), 2000.0)
    frames = tuple(np.clip(base + rng.normal(0, 8.0, base.shape), 0, 16382).astype(np.uint16) for _ in range(4))
    shifts = ((0, 0), (0, 0), (0, 0), (0, 0))
    fused, contrib = fuse_low_band_burst(frames, shifts, noise_dn=8.0, white=16383, feather_sigma=1.2)
    single_err = float(np.sqrt(np.mean((frames[0].astype(float) - base)**2)))
    burst_err = float(np.sqrt(np.mean((fused.astype(float) - base)**2)))
    assert burst_err < single_err
    assert contrib.shape == base.shape
    assert adaptive_sigma_for_registration(2.0, noise_dn=32.0, uncertainty_px=0.5) > 2.0

    _, fconf = fuse_low_band(frames[0], frames[1], (2.0, 2.0), noise_dn=8.0, white=16383, feather_sigma=1.0)
    assert fconf[-1, -1] == 0.0  # out-of-bounds border stays zero under positive shift


def test_expanded_benchmark_suite_runs():
    res = benchmark_cfa_suite.run()
    assert len(res) == len(benchmark_cfa_suite.SCENES) and len(res) >= 6
    for name, metrics in res.items():
        assert metrics["inverse_rms_dn"] <= metrics["single_rms_dn"] + 0.25, f"{name} regressed"
