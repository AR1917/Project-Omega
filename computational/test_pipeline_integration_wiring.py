"""Integration tests for omega_pipeline.py wiring of M011/M096/M100 diagnostics."""
import json
import numpy as np

from omega_pipeline import _process


def test_pipeline_emits_sampling_and_dispatch_provenance(tmp_path):
    rng = np.random.default_rng(99)
    y, x = np.indices((64, 64), dtype=np.float64)
    base = 2000.0 + 400.0 * np.sin(0.15 * x) * np.cos(0.15 * y)
    f0 = np.rint(base + rng.normal(0.0, 4.0, base.shape)).astype(np.uint16)
    f1 = np.rint(base + rng.normal(0.0, 4.0, base.shape)).astype(np.uint16)
    out = tmp_path / "run"
    prov = _process((f0, f1), out, white=16383, noise_dn=4.0, export_variance=False, write_report=False)
    assert prov["physical_verified"] is False
    assert prov["dispatched_mode"] in ("raw_mean", "sr_48mp_candidate", "reference_only")
    assert prov["sampling_mode_qualification"] in ("24mp_native", "48mp_candidate", "96mp_candidate")
    assert 0.0 <= prov["aliasing_risk"] <= 1.0
    disk = json.loads((out / "provenance.json").read_text())
    assert disk["dispatched_mode"] == prov["dispatched_mode"]
    assert disk["physical_verified"] is False
