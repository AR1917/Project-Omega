"""Host contract tests for M081-M100 (omega_dispatch_qualify.py)."""
import omega_dispatch_qualify as odq


def test_m082_extended_resolution_labeling():
    assert odq.label_extended_resolution(24_000_000, resolved_mtf50_ratio=1.0) == "24mp_native"
    assert odq.label_extended_resolution(48_000_000, resolved_mtf50_ratio=1.05) == "48mp_grid_unverified_detail"
    assert odq.label_extended_resolution(48_000_000, resolved_mtf50_ratio=1.35) == "48mp_verified"
    assert odq.label_extended_resolution(96_000_000, resolved_mtf50_ratio=1.2) == "96mp_grid_unverified_detail"
    assert odq.label_extended_resolution(96_000_000, resolved_mtf50_ratio=1.9) == "96mp_verified"


def test_m096_m097_m098_provenance_and_gates():
    rec = {
        "source_sha256": ["a" * 64],
        "model": "ILCE-7M2",
        "cfa_pattern": "RGGB",
        "white_level": 16383,
        "physical_verified": False,
    }
    assert odq.provenance_record_complete(rec)
    bad = dict(rec, source_sha256=["short"])
    assert not odq.provenance_record_complete(bad)

    assert odq.objective_resolution_pass(0.18, 0.19, 5.0, 4.9)
    assert not odq.objective_resolution_pass(0.18, 0.17, 5.0, 4.0)
    assert not odq.objective_resolution_pass(0.18, 0.20, 5.0, 5.5)

    ok_gate = odq.non_compensatory_gate([("rms", 6.0, 5.9, "min"), ("mtf50", 0.18, 0.19, "max")])
    assert ok_gate["passed"]
    fail_gate = odq.non_compensatory_gate([("rms", 6.0, 4.0, "min"), ("mtf50", 0.18, 0.17, "max")])
    assert not fail_gate["passed"] and len(fail_gate["failures"]) == 1


def test_m099_m100_physical_acceptance_and_dispatch():
    pending = odq.physical_acceptance_status(apk_hash_pinned=True)
    assert not pending["accepted"] and pending["status"] == "pending_physical"
    assert len(pending["missing"]) == 4

    assert odq.dispatch_imaging_mode(frame_count=1, registration_ok=True, radiometry_ok=True) == "reference_only"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=False, radiometry_ok=True) == "reference_only"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=True, radiometry_ok=True, parallax_safe=False) == "reference_only"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=True, radiometry_ok=False) == "reference_only"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=True, radiometry_ok=True, has_exposure_bracket=True) == "hdr_merge"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=True, radiometry_ok=True, sampling_qualified_48mp=True) == "sr_48mp_candidate"
    assert odq.dispatch_imaging_mode(frame_count=4, registration_ok=True, radiometry_ok=True) == "raw_mean"
