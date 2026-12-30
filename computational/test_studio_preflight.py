import json
import sys

import numpy as np
import pytest
import tifffile

import omega_studio


def test_preflight_reports_inputs_and_enforces_budget_before_decode(tmp_path, monkeypatch):
    a = np.full((96,128,3),2000,np.uint16)
    b = a.copy()
    b[:, :40] = 7000
    paths = [tmp_path / name for name in ("a.tiff","b.tiff")]
    for path,image in zip(paths,(a,b)):
        tifffile.imwrite(path,image,photometric="rgb")
    target = tmp_path/"review"
    argv = ["omega-studio","nd",str(target),*map(str,paths),"--aligned","--preflight"]
    with monkeypatch.context() as patch:
        patch.setattr(sys,"argv",argv+["--memory-budget-mib","10"])
        patch.setattr(omega_studio,"read",lambda _:pytest.fail("decoded before budget check"))
        with pytest.raises(SystemExit,match="2"):
            omega_studio.main()
    assert not target.exists()
    monkeypatch.setattr(sys,"argv",argv)
    omega_studio.main()
    report = json.loads((target/"report.json").read_text())
    assert report["warnings"]
    assert report["pairs"][0]["rejection_counts"]["photometric_or_alignment_disagreement"] > 0
    assert (target/"index.html").exists()
    assert not (target/"result.tiff").exists()
