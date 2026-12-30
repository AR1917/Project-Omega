import numpy as np
import pytest

from handheld_readiness import advise, screen_row_drift, shutter_limit


def test_mode_prefers_reference_for_incompatible_captures():
    capture = dict(aperture=2.5,focal_mm=50,shutter_s=.01,iso=1600,focus_m=None)
    inputs = [dict(capture=capture),dict(capture=dict(capture,aperture=2.2))]
    report = dict(mode="nd",inputs=inputs,pairs=[dict(overlap=.83,eligible_fraction=.06)])
    assert advise(report)["recommendation"] == "reference_only"
    report["inputs"][1]["capture"] = capture.copy()
    report["pairs"][0]["eligible_fraction"] = .81
    assert advise(report)["recommendation"] == "matched_stack_review"
    report["mode"] = "focus"
    assert advise(report)["recommendation"] == "focus_review"


def test_row_drift_and_motion_limits():
    rows = np.arange(10)
    assert screen_row_drift(rows,np.stack((rows*.2,rows*.1),axis=1))["row_dependence_detected"]
    assert not screen_row_drift(rows,np.ones((10,2)))["row_dependence_detected"]
    assert shutter_limit(10,140) == pytest.approx(1/200)
    assert shutter_limit(0,0) is None


def test_focus_map_preserves_flat_uncertainty_and_masks():
    import cv2
    from handheld_readiness import focus_plane_map
    rng = np.random.default_rng(32)
    sharp = np.full((96,96),1500,np.float32)
    sharp[:, :45] += rng.normal(0,230,(96,45)).astype(np.float32)
    soft = cv2.GaussianBlur(sharp,(0,0),3.)
    support = np.ones((2,96,96),bool)
    support[:, :, :20] = False
    labels,_ = focus_plane_map([sharp,soft],[1,1],support,noise_dn=2,white=16383)
    assert (labels[35:80,34:40] == 0).mean() > .9
    assert (labels[:,75:] == -1).all()
    assert (labels[:, :20] == -1).all()


def test_aperture_advice_uses_chart_values_with_depth_and_motion():
    from handheld_readiness import aperture_advice
    profile = [[2.8,.30,.12],[4,.32,.24],[5.6,.35,.34],[8,.27,.27]]
    opts = dict(focal_mm=50,focus_m=3,subject_m=(2.8,3.2),coc_mm=.02,
                exposure_s=.005,base_aperture=2.8,max_exposure_s=.013)
    result = aperture_advice(profile,**opts)
    assert result["recommendation"]["aperture"] == 4
    assert not result["options"][2]["motion_ok"]
    assert aperture_advice(profile,**dict(opts,subject_m=(1.2,8)))["recommendation"] is None
