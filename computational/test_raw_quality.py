import numpy as np
import pytest
from types import SimpleNamespace
from raw_quality import develop,fit_noise,suppress_false_color,highlight_candidate,convert_linear

class FakeRaw:
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def postprocess(self,**kw):self.kw=kw;return np.zeros((4,5,3),np.uint16)

def test_raw_options():
    r=FakeRaw(); b=SimpleNamespace(imread=lambda p:r,DemosaicAlgorithm=SimpleNamespace(DCB=4),HighlightMode=SimpleNamespace(Blend=2),ColorSpace=SimpleNamespace(Adobe=3))
    assert develop('a.ARW','DCB','Blend','Adobe',b).shape==(4,5,3)
    assert r.kw['demosaic_algorithm']==4 and r.kw['highlight_mode']==2 and r.kw['output_color']==3
    assert r.kw['gamma']==(1,1) and r.kw['no_auto_bright'] and r.kw['output_bps']==16
    with pytest.raises(ValueError):develop('a.jpg',backend=b)

def test_noise_fit():
    rng=np.random.default_rng(9);pairs=[]
    for level in [.1,.3,.5,.7]:
        sd=np.sqrt(.0002*level+.00001);pairs.append(tuple(level+rng.normal(0,sd,50000) for _ in range(2)))
    result=fit_noise(pairs);assert result['shot']==pytest.approx(.0002,rel=.06);assert result['read']==pytest.approx(np.sqrt(.00001),rel=.15)
    with pytest.raises(ValueError):fit_noise(pairs[:2])

def test_chroma_mask():
    a=np.full((7,7,3),30000,np.uint16);a[3,3,0]=40000;mask=np.zeros((7,7),bool);mask[3,3]=True
    b=suppress_false_color(a,mask,1);assert b[3,3,0]==30000;assert np.array_equal(b[...,1],a[...,1]);assert np.array_equal(b[~mask],a[~mask]);assert np.array_equal(suppress_false_color(a,mask,0),a)

def test_highlight():
    a=np.array([[[30000]*3,[65535,63000,62000],[65535]*3,[65535,63000,62000]]],np.uint16);b=np.array([[[31000]*3,[65000,63000,62000],[64000]*3,[65000,65535,62000]]],np.uint16)
    out,mask=highlight_candidate(a,b);assert mask.tolist()==[[False,True,False,False]];assert np.array_equal(out[~mask],a[~mask]);assert np.array_equal(out[mask],b[mask])

def test_wide_gamut():
    a=np.array([[[.2,.4,.6],[0,1,0]]]);b,mask=convert_linear(a,'sRGB','Adobe');assert not mask.any();c,_=convert_linear(b,'Adobe','sRGB');assert np.allclose(c,a)
    c,mask=convert_linear(np.array([[[0.,1.,0.]]]),'Adobe','sRGB');assert mask.item() and c.min()<0

def test_cli_bundle(tmp_path,monkeypatch):
    import raw_quality,sys
    source=tmp_path/'test.ARW';source.write_bytes(b'original');dest=tmp_path/'review.npz'
    a=np.full((4,5,3),30000,np.uint16);b=a.copy();b[0,0,0]+=1
    monkeypatch.setattr(raw_quality,'develop',lambda path,algorithm,*args:a if algorithm=='AHD' else b)
    monkeypatch.setattr(sys,'argv',['raw_quality',str(source),str(dest),'--approve-experimental'])
    raw_quality.main()
    with np.load(dest,allow_pickle=False) as f:
        assert np.array_equal(f['reference'],a) and np.array_equal(f['candidate'],b)
    assert source.read_bytes()==b'original'
    with pytest.raises(SystemExit):raw_quality.main()
