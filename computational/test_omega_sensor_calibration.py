import numpy as np
import pytest

from omega_sensor_calibration import fit_defects,repair_defects


def fixture():
    rng = np.random.default_rng(223)
    dark = np.rint(rng.normal(512,2,(8,48,60))).astype(np.uint16)
    flat = np.rint(rng.normal(1900,12,(8,48,60))).astype(np.uint16)
    dark[:,13,15] += 600
    dark[0,10,10] += 600
    dark[:,:,20] += 300
    flat[:,31,33] = 600
    return dark,flat


def test_distinguishes_persistent_defects_lines_and_single_spikes():
    dark,flat = fixture()
    report = fit_defects(dark,flat,white=4095)
    assert report["hot"].sum()==49 and report["weak"].sum()==1
    assert report["bad_columns"]==[20]
    assert report["transient_dark"][10,10] and not report["defects"][10,10]
    with pytest.raises(ValueError,match="independent"):
        fit_defects([dark[0]]*3,flat,white=4095)


def test_repairs_use_phase_and_emit_provenance_without_touching_highlights():
    dark,flat = fixture()
    mask = fit_defects(dark,flat,white=4095)["defects"]
    y,x = np.indices(mask.shape)
    truth = (700+100*(2*(y%2)+x%2)).astype(np.uint16)
    a = truth.copy()
    a[mask] = 50
    a[4,4] = truth[4,4] = 4095
    supported = np.zeros_like(mask)
    supported[31,33]=True
    out,provenance = repair_defects(a,mask,white=4095,auxiliary=truth,support=supported)
    np.testing.assert_array_equal(out,truth)
    assert provenance[31,33]==2 and provenance[13,15]==1
    np.testing.assert_array_equal(provenance!=0,mask)


def test_phase_noise_validates_independent_captures_and_detects_gain_drift():
    from omega_sensor_calibration import qualify_phase_noise
    rng = np.random.default_rng(212)
    y,x = np.indices((64,72))
    gain = .15+.15*(2*(y%2)+x%2)
    dark = lambda: np.rint(rng.normal(512,4,(8,*y.shape))).astype(np.uint16)
    def flat(levels, multiple=1):
        return np.stack([np.rint(512+s+rng.normal(0,np.sqrt(16+s*gain*multiple),
                  (2,*y.shape))).astype(np.uint16) for s in levels])
    d,c = dark(),dark()
    train = flat([400,1000,2200,2800])
    report = qualify_phase_noise(d,train,c,flat([850,1800]),white=4095)
    assert report["qualified"]
    np.testing.assert_allclose([r["model"]["shot_gain"] for r in report["phases"]],
                               [.15,.3,.45,.6],rtol=.10)
    assert not qualify_phase_noise(d,train,c,flat([850,1800],multiple=2),white=4095)["qualified"]
    with pytest.raises(ValueError,match="outside"):
        qualify_phase_noise(d,train,c,flat([3100]),white=4095)
