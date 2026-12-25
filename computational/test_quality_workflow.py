import json
from types import SimpleNamespace
import numpy as np
import pytest
import quality_workflow as q
import precision_raw as p
from test_precision_raw import flats
from test_fidelity import record,runner


def test_streaming(tmp_path):
    pairs=flats(); mapped=[]
    for i,pair in enumerate(pairs):
        files=[]
        for j,a in enumerate(pair):
            path=tmp_path/f'{i}-{j}.npy';np.save(path,a);files.append(np.load(path,mmap_mode='r'))
        mapped.append(files)
    ref=p.calibrate_channels(pairs)
    for rows in (1,17,64):
        for a,b in zip(q.streaming_calibration(iter(mapped),rows),ref):
            assert a==pytest.approx(b,rel=1e-8,abs=1e-12)
    with pytest.raises(ValueError):q.streaming_calibration(mapped+[mapped[0]])
    with pytest.raises(ValueError):q.streaming_calibration(mapped,0)


def test_directional():
    a=np.full((130,32,3),.3,np.float32);a[64:]=.7;b=(1-a).copy();b[0,0]=.995;b[0,1]=.005
    r=q.directional_review(a,b);assert r['vertical_gradient_reversals']==32*3 and r['horizontal_gradient_reversals']==0
    assert r['new_near_highlight_samples']==3 and r['new_near_shadow_samples']==3
    assert q.directional_review(a,a)['vertical_gradient_reversals']==0


def test_reopen(tmp_path):
    a=np.full((32,32,3),.3,np.float32);b=a.copy();b[0,0]=.8;path=tmp_path/'r.npz';r=p.review_bundle(path,a,b,{'directional_review':q.directional_review(a,b)})
    assert q.reopen_bundle(path)==r
    b[1,1]=.4;np.savez(path,reference=a,candidate=b,report=json.dumps(r))
    with pytest.raises(ValueError):q.reopen_bundle(path)
    b[1,1]=.3;r['provenance']['directional_review']['vertical_gradient_reversals']=99;np.savez(path,reference=a,candidate=b,report=json.dumps(r))
    with pytest.raises(ValueError):q.reopen_bundle(path)


def test_benchmark():
    r=q.benchmark();c=r['cases'];assert r['synthetic'] and not r['automatic_approval']
    assert c['identity']['rmse']==0 and c['blur']['gradient_energy']<c['identity']['gradient_energy']<c['overshoot']['gradient_energy']
    assert c['overshoot']['diagnostics']['local_overshoot_samples']>0


def test_workflow(tmp_path):
    class Raw:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def postprocess(self,**kw):return np.full((32,32,3),30000+kw['demosaic_algorithm'],np.uint16)
    backend=SimpleNamespace(imread=lambda _:Raw(),DemosaicAlgorithm=SimpleNamespace(AHD=1,DCB=2),HighlightMode=SimpleNamespace(Clip=0),ColorSpace=SimpleNamespace(sRGB=1))
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');d=tmp_path/'review.npz';r=q.raw_review(s,d,backend=backend,metadata_runner=runner(record()))
    assert q.reopen_bundle(d)==r and r['provenance']['candidate_development']['algorithm']=='DCB' and s.read_bytes()==b'fixture'
    with pytest.raises(ValueError):q.raw_review(s,d,backend=backend,metadata_runner=runner(record()))


def test_cli_requires_approval(monkeypatch):
    import sys
    monkeypatch.setattr(sys,'argv',['quality_workflow','raw','a.arw','r.npz'])
    with pytest.raises(SystemExit):q.main()
