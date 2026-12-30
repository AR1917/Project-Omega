import cv2
import numpy as np
from omega_macro import check_coverage, composite_macro, plan_bracket


def test_planned_range_has_overlap_and_detects_missing_steps():
    optics = dict(focal_mm=50,aperture=5.6,coc_mm=.015)
    plan = plan_bracket(.42,.46,**optics)
    measured = plan["frames_m"]
    assert len(measured)>2
    assert check_coverage(.42,.46,measured,**optics)["modeled_covered"]
    wrong = check_coverage(.42,.46,[measured[0],measured[0],measured[-1]],**optics)
    assert wrong["gaps_diopters"] and wrong["stalled_or_reversed_steps"] == [1]
    assert plan_bracket(.42,.46,max_frames=2,**optics)["frames_m"]==[]


def test_macro_preserves_anchor_in_unsupported_regions_and_boundaries():
    rng = np.random.default_rng(576)
    original = np.full((100,112,3),1200.)
    texture = 130*np.sin(np.indices(original.shape[:2])[1]*.9)+rng.normal(0,15,(100,112))
    original[:,15:96] += texture[:,15:96,None]
    ref = cv2.GaussianBlur(original,(0,0),3)
    support = np.ones((2,100,112),bool)
    support[1,38:57,46:69] = False
    output,report = composite_macro([ref,original],[1,1],support,noise_dn=1,white=4095)
    chosen = report["source_changed"]
    assert chosen.any() and not chosen[38:57,46:69].any()
    assert not chosen[:3].any()
    np.testing.assert_array_equal(output[~chosen],ref[~chosen])
    assert np.mean((output-original)**2) < .65*np.mean((ref-original)**2)
