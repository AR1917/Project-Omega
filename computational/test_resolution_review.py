import numpy as np
import cv2
import pytest
from resolution_review import sampling,heldout,texture,optical_compare,review

SH=[(0,0),(.5,0),(0,.5),(.5,.5)]
def fixture():
    a=np.random.default_rng(5).uniform(.1,.8,(64,64,3)).astype(np.float32)
    return a,[a[y::2,x::2].copy() for x,y in [(0,0),(1,0),(0,1),(1,1)]]

def test_phases():
    assert sampling(SH,[1]*4)['phase_counts']==[1]*4
    assert not sampling([(0,0)]*4,[1]*4)['all_phases']
    assert not sampling(SH,[1,1,1,.1])['all_phases']

def test_projection():
    a,fs=fixture(); b=cv2.resize(fs[0],(64,64)); f=a[1::2,1::2].copy()
    r=heldout(a,b,f,(.5,.5),np.ones((64,64)),[[1]])
    assert r['candidate_mse']==0 and r['lower_error']

def test_projection_no_support():
    a,fs=fixture()
    with pytest.raises(ValueError): heldout(a,a,fs[0],(0,0),np.zeros((64,64)),[[1]])

def test_texture():
    a,_=fixture(); r=texture(a,a); assert r['fine']['attenuated']==0 and r['fine']['amplified']==0
    b=cv2.GaussianBlur(a,(0,0),2); assert texture(a,b)['fine']['attenuated']>.8

def test_optical():
    y,x=np.indices((96,96)); a=np.repeat(np.where(x>.2*y+36,.8,.2).astype(np.float32)[...,None],3,axis=2)
    a=cv2.GaussianBlur(a,(0,0),1); b=cv2.GaussianBlur(a,(0,0),2)
    r=optical_compare(a,b,.2,36); assert r['reference']['mtf50']>r['candidate']['mtf50']

def test_review():
    a,fs=fixture(); f=cv2.remap(a,*[z.astype(np.float32) for z in np.meshgrid(np.arange(32)*2+.5,np.arange(32)*2+.5)],cv2.INTER_LINEAR)
    out,s,r=review(fs,SH,[1]*4,f,(.25,.25),[[1]])
    np.testing.assert_array_equal(out,a); assert r['projection']['lower_error'] and not r['automatic_master_export']

def test_holdout_leak():
    a,fs=fixture()
    with pytest.raises(ValueError): review(fs,SH,[1]*4,fs[0],(0,0),[[1]])

def test_reference_anchor():
    a,fs=fixture(); f=(fs[0]*.99).astype(np.float32)
    with pytest.raises(ValueError,match='anchor'): review(fs,[SH[1],SH[0],SH[2],SH[3]],[1]*4,f,(0,0),[[1]])
