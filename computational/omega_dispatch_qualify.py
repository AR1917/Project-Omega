"""M082, M096-M100 (OMG-HH-0811..0820, 0951..1000): Extended-resolution labeling,
provenance completeness, objective resolution benchmark gate, non-compensatory
quality gate, physical acceptance checklist status, and evidence-driven mode dispatch.

Host-testable and strictly honest about physical_verified=False.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# M082: Extended-resolution honest labeling
# ---------------------------------------------------------------------------

def label_extended_resolution(pixel_count, *, resolved_mtf50_ratio, min_ratio_for_claim=1.25):
    """Distinguish output pixel count from genuinely verified resolving power."""
    if not (np.isfinite(resolved_mtf50_ratio) and pixel_count > 0):
        return "native_reference"
    if pixel_count >= 90_000_000:
        return "96mp_verified" if resolved_mtf50_ratio >= 1.8 else "96mp_grid_unverified_detail"
    if pixel_count >= 45_000_000:
        return "48mp_verified" if resolved_mtf50_ratio >= min_ratio_for_claim else "48mp_grid_unverified_detail"
    return "24mp_native"


# ---------------------------------------------------------------------------
# M096: Reference dataset & provenance verification
# ---------------------------------------------------------------------------

REQUIRED_PROVENANCE_KEYS = (
    "source_sha256",
    "model",
    "cfa_pattern",
    "white_level",
    "physical_verified",
)


def provenance_record_complete(record):
    """Verify a provenance manifest dict carries required non-empty fields."""
    if not isinstance(record, dict):
        return False
    for k in REQUIRED_PROVENANCE_KEYS:
        if k not in record or record[k] is None:
            return False
    hashes = record.get("source_sha256")
    if isinstance(hashes, (list, tuple)):
        if not hashes or any(not isinstance(h, str) or len(h) != 64 for h in hashes):
            return False
    elif not isinstance(hashes, str) or len(hashes) != 64:
        return False
    return isinstance(record["physical_verified"], bool)


# ---------------------------------------------------------------------------
# M097: Objective resolution benchmark check
# ---------------------------------------------------------------------------

def objective_resolution_pass(predecessor_mtf50, candidate_mtf50, false_chroma_before, false_chroma_after, *, eps=1e-9):
    """Require MTF50 non-regression AND false-chroma non-regression."""
    vals = (predecessor_mtf50, candidate_mtf50, false_chroma_before, false_chroma_after)
    if not all(np.isfinite(v) for v in vals):
        return False
    return (
        float(candidate_mtf50) >= float(predecessor_mtf50) - eps
        and float(false_chroma_after) <= float(false_chroma_before) + eps
    )


# ---------------------------------------------------------------------------
# M098: Non-compensatory image quality gate
# ---------------------------------------------------------------------------

def non_compensatory_gate(metrics, *, eps=1e-9):
    """Reject if ANY tracked metric regresses (no averaging away regressions).

    `metrics`: list of (name, predecessor, candidate, direction) where direction is 'min' or 'max'.
    """
    failures = []
    for name, pred, cand, direction in metrics:
        if not (np.isfinite(pred) and np.isfinite(cand)):
            failures.append(f"{name}: non-finite")
            continue
        if direction == "min" and float(cand) > float(pred) + eps:
            failures.append(f"{name}: {cand} > {pred}")
        elif direction == "max" and float(cand) < float(pred) - eps:
            failures.append(f"{name}: {cand} < {pred}")
        elif direction not in ("min", "max"):
            failures.append(f"{name}: invalid direction {direction!r}")
    return {"passed": len(failures) == 0, "failures": failures}


# ---------------------------------------------------------------------------
# M099: Physical camera acceptance checklist
# ---------------------------------------------------------------------------

def physical_acceptance_status(*, apk_hash_pinned=False, rollback_verified=False,
                               matched_bursts_captured=False, thermal_checked=False,
                               interrupted_write_tested=False):
    """Compute honest physical camera readiness; never reports accepted without all checks."""
    checks = {
        "apk_hash_pinned": bool(apk_hash_pinned),
        "rollback_verified": bool(rollback_verified),
        "matched_bursts_captured": bool(matched_bursts_captured),
        "thermal_checked": bool(thermal_checked),
        "interrupted_write_tested": bool(interrupted_write_tested),
    }
    accepted = all(checks.values())
    missing = [k for k, v in checks.items() if not v]
    return {"accepted": accepted, "status": "hardware_verified" if accepted else "pending_physical", "missing": missing}


# ---------------------------------------------------------------------------
# M100: Evidence-driven intelligent mode dispatch
# ---------------------------------------------------------------------------

def dispatch_imaging_mode(*, frame_count, registration_ok, radiometry_ok,
                          has_exposure_bracket=False, has_focus_bracket=False,
                          is_panorama_intent=False, sampling_qualified_48mp=False,
                          parallax_safe=True):
    """Conservatively pick the highest-evidence processing mode."""
    if frame_count < 2 or not registration_ok:
        return "reference_only"
    if is_panorama_intent:
        return "panorama"
    if not parallax_safe:
        return "reference_only"
    if has_focus_bracket:
        return "focus_stack"
    if has_exposure_bracket and radiometry_ok:
        return "hdr_merge"
    if not radiometry_ok:
        return "reference_only"
    if sampling_qualified_48mp:
        return "sr_48mp_candidate"
    return "raw_mean"
