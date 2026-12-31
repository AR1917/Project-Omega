"""Sprint 4: Parallax, occlusion, and moving-subject detection benchmark.

Generates synthetic multi-depth-plane scenes with viewpoint parallax and
independently moving subjects, estimates local displacement directly from
pixels, and quantifies false rejection, missed motion, and residual error.
"""
from __future__ import annotations

import json
import numpy as np

try:
    from .omega_geometry import estimate_local_displacement_and_masks
except ImportError:
    from omega_geometry import estimate_local_displacement_and_masks


def _make_multiplane_pair(h=192, w=192, seed=404):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bg = (
        0.35 * np.sin(xx * 0.11) * np.cos(yy * 0.09)
        + 0.25 * np.sin((xx + yy) * 0.18)
        + 0.40 * ((xx // 12 + yy // 12) % 2)
    ).astype(np.float32)
    bg += rng.normal(0.0, 0.015, size=(h, w)).astype(np.float32)

    # Foreground parallax object (box [40:96, 40:96]) shifted by (+5, +3) relative to bg
    fg_mask = np.zeros((h, w), dtype=bool)
    fg_mask[40:96, 40:96] = True

    # Moving subject (box [116:164, 116:164]) shifted by (-6, +4) relative to bg
    mov_mask = np.zeros((h, w), dtype=bool)
    mov_mask[116:164, 116:164] = True

    ref = bg.copy()
    fg_tex = (0.5 * np.sin(xx * 0.21) * np.cos(yy * 0.19) + 0.4 * rng.normal(0.0, 0.25, size=(h, w))).astype(np.float32)
    mov_tex = (0.5 * np.cos(xx * 0.17) * np.sin(yy * 0.23) + 0.4 * rng.normal(0.0, 0.25, size=(h, w))).astype(np.float32)
    ref[fg_mask] = fg_tex[fg_mask]
    ref[mov_mask] = mov_tex[mov_mask]

    # Viewpoint shift on bg: (+1, +1)
    src = np.roll(bg, shift=(1, 1), axis=(0, 1))
    # Parallax on fg: (+4, +3)
    fg_shifted = np.roll(fg_mask, shift=(4, 3), axis=(0, 1))
    src[fg_shifted] = np.roll(ref, shift=(4, 3), axis=(0, 1))[fg_shifted]
    # Moving subject: (-3, +3)
    mov_shifted = np.roll(mov_mask, shift=(-3, 3), axis=(0, 1))
    src[mov_shifted] = np.roll(ref, shift=(-3, 3), axis=(0, 1))[mov_shifted]

    gt_anomaly = fg_mask | mov_mask
    return ref, src, gt_anomaly


def run_parallax_motion_benchmark(seed=404):
    ref, src, gt_anomaly = _make_multiplane_pair(seed=seed)
    est = estimate_local_displacement_and_masks(ref, src)
    assert est is not None
    pred = est["motion_parallax_mask"]

    # Evaluate interior (avoid 10px border wrap)
    core = np.zeros_like(gt_anomaly)
    core[12:-12, 12:-12] = True
    gt_c = gt_anomaly[core]
    pred_c = pred[core]

    tp = int((gt_c & pred_c).sum())
    fp = int((~gt_c & pred_c).sum())
    fn = int((gt_c & ~pred_c).sum())
    tn = int((~gt_c & ~pred_c).sum())

    false_rejection_rate = fp / max(fp + tn, 1)
    missed_motion_rate = fn / max(tp + fn, 1)
    bg_weights_mean = float(est["confidence_weights"][core & ~gt_anomaly].mean())
    anomaly_weights_mean = float(est["confidence_weights"][core & gt_anomaly].mean())

    return {
        "seed": seed,
        "physical_verified": False,
        "false_rejection_rate": float(false_rejection_rate),
        "missed_motion_rate": float(missed_motion_rate),
        "bg_confidence_mean": bg_weights_mean,
        "anomaly_confidence_mean": anomaly_weights_mean,
        "occlusion_fraction": float(est["occlusion_mask"][core].mean()),
    }


if __name__ == "__main__":
    print(json.dumps(run_parallax_motion_benchmark(), indent=2))
