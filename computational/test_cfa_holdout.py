from benchmark_cfa_holdout import run


def test_independent_pixel_integrated_scenes_improve_with_calibrated_noise():
    report = run()
    assert {case["scene"] for case in report["cases"]} == {
        "slanted_edge", "fine_texture", "deep_shadow"}
    for case in report["cases"]:
        assert case["inverse"]["rms_dn"] < case["single"]["rms_dn"]
        assert len(case["inverse"]["phase_rms_dn"]) == 4
