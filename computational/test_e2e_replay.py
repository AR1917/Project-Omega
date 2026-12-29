import cv2
import numpy as np

from compare_reports import compare_json_dicts
from omega_pipeline import run_mosaic_pipeline


def test_end_to_end_pipeline_and_compare_replay(tmp_path):
    """Replay two presets through omega_pipeline.py and diff via compare_reports.py (#98)."""
    rng = np.random.default_rng(91)
    base = np.full((64, 80), 2000.0, dtype=np.float32)
    for cy, cx, r, val in ((18, 22, 7, 3400), (42, 48, 9, 1100), (24, 62, 6, 3600)):
        cv2.circle(base, (cx, cy), r, float(val), -1)
    f0 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)

    p1 = run_mosaic_pipeline((f0, f1), tmp_path / "run_balanced", preset="balanced", noise_dn=6.0)
    p2 = run_mosaic_pipeline((f0, f1), tmp_path / "run_low_noise", preset="low_noise", noise_dn=6.0)
    deltas = compare_json_dicts(p1, p2)
    assert deltas["accepted_frame_count"]["delta"] == 0
    assert (tmp_path / "run_balanced" / "variance.tiff").exists()
    assert (tmp_path / "run_low_noise" / "variance.tiff").exists()
