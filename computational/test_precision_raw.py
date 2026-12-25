import json
from types import SimpleNamespace
import numpy as np
import pytest
import precision_raw as p
from test_raw_quality import FakeRaw


def test_develop_record(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'original'); r=FakeRaw(); b=SimpleNamespace(imread=lambda path:r,DemosaicAlgorithm=SimpleNamespace(AHD=1),HighlightMode=SimpleNamespace(Clip=0),ColorSpace=SimpleNamespace(sRGB=1),__version__='mock')
    a,m=p.develop_record(s,backend=b)
    assert m['output_sha256']==p.array_hash(a) and m['backend_version']=='mock' and m['gamma']==[1,1] and s.read_bytes()==b'original'
    def mutate(path): s.write_bytes(b'changed');return r
    b.imread=mutate
    with pytest.raises(IOError):p.develop_record(s,backend=b)


def flats():
    rng=np.random.default_rng(123); shot=np.array([.0001,.0002,.0004]); read=np.array([.00001,.00002,.00003]);
    return [tuple((level+rng.normal(0,np.sqrt(shot*level+read),(160,160,3))).astype(np.float32) for _ in range(2)) for level in [.1,.3,.5,.7]]


def test_channels():
    pairs=flats(); fit=p.calibrate_channels(pairs)
    assert [f['shot'] for f in fit]==pytest.approx([.0001,.0002,.0004],rel=.08)
    assert [f['read']**2 for f in fit]==pytest.approx([.00001,.00002,.00003],rel=.2)
    with pytest.raises(ValueError):p.calibrate_channels(pairs+[pairs[0]])


def test_evidence(tmp_path):
    paths=[]
    for i,pair in enumerate(flats()):
        q=[]
        for j,a in enumerate(pair):
            f=tmp_path/f'{i}-{j}.npy';np.save(f,a);q.append(f)
        paths.append(q)
    identity=dict(camera='ILCE-7M2',lens='GM II',focal_mm=50,aperture=5.6,iso=100,encoding='linear-sRGB',development_id='test')
    r=p.calibration_evidence(paths,identity);assert p.verify_calibration(r,paths,identity)==r
    with pytest.raises(ValueError):p.verify_calibration(r,paths,dict(identity,iso=200))
    a=np.load(paths[0][0]);a[0,0,0]+=.001;np.save(paths[0][0],a)
    with pytest.raises(ValueError):p.verify_calibration(r,paths,identity)


def test_edges():
    a=np.full((32,32,3),.3,np.float32);a[:,16:]=.7;b=a.copy();b[:,15]=.1;b[:,16]=.9;b[0,0]=1;b[0,1]=0
    r=p.edge_review(a,b);assert r['local_overshoot_samples']>0 and r['new_highlight_samples']==3 and r['new_shadow_samples']==3
    assert p.edge_review(a,a)['local_overshoot_samples']==0
    c=a[:,::-1].copy();assert p.edge_review(a,c)['horizontal_gradient_reversals']>0


def test_bundle(tmp_path):
    a=np.full((16,16,3),.3,np.float32);b=a.copy();b[0,0]=.5;dest=tmp_path/'review.npz';r=p.review_bundle(dest,a,b,{'source':'synthetic'})
    with np.load(dest,allow_pickle=False) as z:assert np.array_equal(z['reference'],a) and np.array_equal(z['candidate'],b) and json.loads(str(z['report']))==r
    assert not r['automatic_approval']
    with pytest.raises(ValueError):p.review_bundle(dest,a,b,{})
    with pytest.raises(ValueError):p.review_bundle(tmp_path/'bad.npz',a,b,{'invalid':float('nan')})
    assert not (tmp_path/'bad.npz').exists()
