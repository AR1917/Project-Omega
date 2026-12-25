import numpy as np
import pytest
import cv2
from dataclasses import replace
from guarded_stack import Capture,validate,sharpness_score,align_mask,evaluate,compare,export_review

M=Capture('ILCE-7M2','SEL2470GM2',50,5.6,.01,100,'linear-sRGB','fixed')
def scene():
    a=np.random.default_rng(11).random((96,96,3),dtype=np.float32)*.6+.2
    return cv2.GaussianBlur(a,(5,5),.8)

def test_metadata():
    a=scene(); validate([a,a],[M,M])
    for m in [replace(M,iso=200),replace(M,lens='other'),replace(M,focus_id='other'),replace(M,seconds=.02),replace(M,encoding='linear-AdobeRGB')]:
        with pytest.raises(ValueError): validate([a,a],[M,m])

def test_bad_pixels():
    a=scene(); b=a.copy(); b[0,0]=np.nan
    with pytest.raises(ValueError): validate([a,b],[M,M])

def test_sharpness():
    a=scene(); b=cv2.GaussianBlur(a,(9,9),2)
    assert sharpness_score(a,0,1e-6)>sharpness_score(b,0,1e-6)
    noise=np.random.default_rng(2).normal(0,.01,a.shape).astype(np.float32)
    assert abs(sharpness_score(a+noise,0,.0001)-sharpness_score(a,0,0))<.0001

def test_motion_mask(monkeypatch):
    monkeypatch.setattr("guarded_stack.translation",lambda a,b: ((0.,0.),1.))
    a=scene(); b=a.copy(); b[40:48,40:48]+=.15
    _,ok,_=align_mask(a,b,0,1e-6)
    assert not ok[40:48,40:48].any() and ok.mean()>.5

def test_stack():
    a=scene(); b=a+np.random.default_rng(4).normal(0,.001,a.shape).astype(np.float32)
    ref,c,s,r=evaluate([a,b],[M,M],0,1e-6)
    assert len(r['accepted'])==2 and np.any(s>1) and np.array_equal(c[s==1],ref[s==1])
    assert not compare(ref,c,s)['blocked']

def test_duplicate():
    a=scene(); ref,c,s,r=evaluate([a,a.copy()],[M,M],0,0)
    assert len(r['accepted'])==1 and np.array_equal(ref,c)

def test_gate(tmp_path):
    a=scene(); b=a.copy(); b[0,0]+=.001; s=np.ones(a.shape[:2],np.float32); p=tmp_path/'review.npz'
    with pytest.raises(ValueError): export_review(p,a,b,s,{},approve=True)
    s[0,0]=2
    with pytest.raises(ValueError): export_review(p,a,b,s,{})
    export_review(p,a,b,s,{},approve=True)
    with np.load(p) as z: assert np.array_equal(z['candidate'],b)
    with pytest.raises(ValueError): export_review(p,a,b,s,{},approve=True)

def test_clipping():
    a=scene(); b=a.copy(); b[0,0]=1; s=np.full(a.shape[:2],2,np.float32)
    assert compare(a,b,s)['blocked']


def test_motion_end_to_end():
    a=scene(); b=a.copy(); b[40:48,40:48]+=.15
    ref,c,s,r=evaluate([a,b],[M,M],0,1e-6)
    assert np.array_equal(c[40:48,40:48],ref[40:48,40:48])

def test_registration_reject(monkeypatch):
    monkeypatch.setattr("guarded_stack.translation",lambda a,b: ((1.,0.),1.))
    with pytest.raises(ValueError,match='Inconsistent'): align_mask(scene(),scene(),0,0)
