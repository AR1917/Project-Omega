import numpy as np

from benchmark_cfa_detail import run
from cfa_translation import fuse


def test_rejection_diagnostics_preserve_original_decision():
    rng = np.random.default_rng(14)
    reference = rng.integers(1000, 1100, (24, 32), dtype=np.uint16)
    source = rng.integers(1000, 1100, (24, 32), dtype=np.uint16)
    a, mask = fuse(reference, source, (1.25, -.5), white=4000, noise_dn=6)
    b, same_mask, diag = fuse(reference, source, (1.25, -.5), white=4000,
                               noise_dn=6, return_diagnostics=True)
    assert np.array_equal(a, b)
    assert np.array_equal(mask, same_mask)
    assert sum(diag["exclusive_counts"].values()) == mask.size - mask.sum()
    assert np.array_equal(a[~mask], reference[~mask])


def test_detail_benchmark_reports_failure_not_only_rms():
    report = run()
    single, supplied, automatic = (report["results"][k] for k in
                                   ("single", "supplied", "automatic"))
    assert supplied["edge"]["mtf50"] > 0
    assert supplied["edge"]["mtf10"] > supplied["edge"]["mtf50"]
    assert set(supplied["phase_rms_dn"]) == {"R", "G1", "G2", "B"}
    assert sum(supplied["exclusive_rejections"].values()) == 320*416-round(supplied["coverage"]*320*416)
    assert abs(automatic["estimated_shift"][0]-1.25) < .25
    assert single["false_chroma_rms_dn"] >= 0
