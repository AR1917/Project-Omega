"""Synthetic rotation, scale, homography, and parallax holdout benchmark."""
from __future__ import annotations

import json
import cv2
import numpy as np

from omega_geometry import (
    decompose_similarity,
    detect_parallax_discontinuities,
    parallax_safe_mask,
    select_simplest_model,
    tiled_shift_field,
    validate_homography,
    validate_similarity_bounds,
)
from omega_sampling import aliasing_risk_score, qualify_resolution_mode


def run(*, seed: int = 401) -> dict:
    rng = np.random.default_rng(seed)
    h, w = 192, 256
    y, x = np.indices((h, w), dtype=np.float32)
    ref = (
        1000.0
        + 400.0 * np.sin(0.11 * x) * np.cos(0.09 * y)
        + 300.0 * np.tanh((x - 0.2 * y - 96.0) / 2.0)
        + rng.normal(0.0, 4.0, (h, w))
    ).astype(np.float32)

    # 1. Known similarity transform (3.5 deg rotation, 1.02x scale, (2.5, -1.5) shift)
    ang = np.radians(3.5)
    scale = 1.02
    sim = np.array([
        [scale * np.cos(ang), -scale * np.sin(ang), 2.5],
        [scale * np.sin(ang), scale * np.cos(ang), -1.5],
    ], dtype=np.float64)
    decomp = decompose_similarity(sim)
    sim_ok = validate_similarity_bounds(sim)

    # 2. Subpixel-shifted burst + parallax-injected center tile
    src = cv2.warpAffine(ref, np.float32([[1.0, 0.0, 1.25], [0.0, 1.0, -0.5]]), (w, h), flags=cv2.INTER_LINEAR)
    shifts, responses = tiled_shift_field(ref, src, tile_size=64, min_response=0.05)
    safe_clean = parallax_safe_mask(shifts, max_mad_px=1.0, jump_px=1.5)

    # Inject a 4.5 px parallax jump in the center tile
    shifts_parallax = shifts.copy()
    shifts_parallax[1, 1] = np.array([shifts[1, 1, 0] + 4.5, shifts[1, 1, 1]])
    flagged = detect_parallax_discontinuities(shifts_parallax, jump_px=1.5)
    safe_parallax = parallax_safe_mask(shifts_parallax, max_mad_px=1.0, jump_px=1.5)

    # 3. Model selection & homography conditioning
    model_choice = select_simplest_model({
        "translation": {"holdout_rms_px": 0.42, "valid": True},
        "similarity": {"holdout_rms_px": 0.14, "valid": True},
        "homography": {"holdout_rms_px": 0.09, "valid": True},
    })
    homog_ok = validate_homography(np.eye(3), (h, w))

    # 4. Sampling diversity qualification
    diverse_shifts = [(0.0, 0.0), (0.0, 0.5), (0.5, 0.0), (0.5, 0.5)]
    mode_48 = qualify_resolution_mode(diverse_shifts)
    risk_48 = aliasing_risk_score(diverse_shifts)

    return {
        "seed": seed,
        "physical_verified": False,
        "similarity": {
            "scale": decomp["scale"],
            "angle_deg": decomp["angle_deg"],
            "bounds_ok": sim_ok,
        },
        "tiled_registration": {
            "grid_shape": list(shifts.shape[:2]),
            "clean_safe_fraction": float(safe_clean.mean()),
            "parallax_center_flagged": bool(flagged[1, 1]),
            "parallax_center_excluded": bool(not safe_parallax[1, 1]),
        },
        "model_selection": {
            "selected": model_choice,
            "identity_homography_ok": homog_ok,
        },
        "sampling_diversity": {
            "qualified_mode": mode_48,
            "aliasing_risk": risk_48,
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
