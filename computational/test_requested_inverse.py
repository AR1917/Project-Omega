import numpy as np

from benchmark_area_footprint import run
from cfa_inverse import observation, reconstruct


def test_area_forward_and_adjoint():
    rng = np.random.default_rng(17)
    a = rng.normal(size=(18, 20))
    fwd, adj, valid = observation(a.shape, (.37, -.23), kernel="area")
    data = rng.normal(size=valid.sum())
    np.testing.assert_allclose(fwd(np.ones_like(a)), 1)
    np.testing.assert_allclose(np.dot(fwd(a), data), np.sum(a*adj(data)))
    for case in run()["cases"]:
        assert np.isfinite(list(case["rms_dn"].values())).all()
    low = run()["cases"][0]["rms_dn"]
    assert low["area"] < low["bicubic"]


def test_phase_clipping_and_solver_reports():
    ref = np.full((32, 44), 800, np.uint16)
    src = np.full_like(ref, 804)
    out, report = reconstruct((ref, src), ((0, 0), (0, 0)), white=(800, 1200, 1300, 1400),
                              noise_dn=5, regularization=.2, return_diagnostics=True)
    assert (out[::2, ::2] == 800).all()
    assert (out[1::2, 1::2] == 802).all()
    assert all(phase["converged"] for phase in report)
