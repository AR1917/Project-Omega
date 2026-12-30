import numpy as np
import pytest
from omega_sampling import analyze_cfa_sampling


def test_phase_support_distinguishes_missing_color_and_alias_duplicates():
    shifts = [(0,0),(0,1),(1,0),(1,1),(0,2)]
    weight = np.ones((2,5,4))
    weight[1,3:,2] = 0
    report = analyze_cfa_sampling(shifts,weight)
    good,bad = report["tiles"]
    assert good["geometry_support"] and not bad["geometry_support"]
    assert good["planes"][0]["unique_frames"] == 4
    assert good["planes"][0]["condition"] == pytest.approx(1)
    assert bad["planes"][2]["condition"] is None
    assert not report["resolution_verified"]


def test_chooses_diversity_over_cluster():
    shifts = [(0,0),(.08,.12),(0,1),(1,0),(1,1)]
    report = analyze_cfa_sampling(shifts,np.ones((1,5,4)))
    p = report["tiles"][0]["planes"][0]
    assert p["condition"] == pytest.approx(1)
    assert 1 not in p["selected_frames"]


def test_single_axis_samples_do_not_qualify():
    shifts = [(0,x) for x in (0,.5,1,1.5)]
    result = analyze_cfa_sampling(shifts,np.ones((1,4,4)))
    assert not result["tiles"][0]["geometry_support"]
