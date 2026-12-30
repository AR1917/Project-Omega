import numpy as np
import pytest

from omega_dark import apply_banding, fit_banding


def test_measured_banding_reduces_row_error_on_heldout_darks():
    rng = np.random.default_rng(381)
    y = np.arange(48)
    base = 512 + 10*np.sin(y*.4)
    draws = np.rint(base[None,:,None]+rng.normal(0,2,(10,48,72))).astype(np.uint16)
    profile,report = fit_banding(draws[:6],draws[6:])
    assert all(r["after_dn"]<r["before_dn"]/2 for r in report)
    image = draws[-1].copy()
    image[0,0] = 4095
    corrected = apply_banding(image,profile,report,white=4095)
    assert corrected[0,0]==image[0,0]
    with pytest.raises(ValueError,match="independent"):
        fit_banding(draws[:6],draws[2:6])
