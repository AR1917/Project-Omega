import numpy as np
import pytest
import capture_review as c
import precision_raw as p
from test_integrated_quality import mock


def test_motion():
    r=c.motion_budget(4,.04,.01,1000,6000,1)
    assert r['estimated_pixels']==6 and r['upper_pixels']==7.5 and not r['automatic_control']
    with pytest.raises(ValueError):c.motion_budget(1,0,.01,1000,6000)


def test_focus():
    a=np.full((48,48,3),.4,np.float32);a[:16,:16:2,1]=.6; before=a.copy()
    r=c.focus_regions(a,0,0);assert r[0]['detail_energy']>0 and all(x['detail_energy']==0 for x in r[1:]);assert np.array_equal(a,before)
    assert c.focus_regions(a,0,.1)[0]['detail_energy']==0


def test_aperture():
    r=c.aperture_options(70,3,[2.8,8,16]);assert r[0]['near_m']>r[1]['near_m']>r[2]['near_m'];assert r[0]['far_m']<r[1]['far_m'];assert r[0]['airy_diameter_pixels']<r[2]['airy_diameter_pixels']
    assert c.aperture_options(24,100,[8])[0]['far_m'] is None


def test_replay(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');_,r=p.develop_record(s,backend=mock());assert c.replay(s,r,mock())['exact'];s.write_bytes(b'changed')
    with pytest.raises(ValueError):c.replay(s,r,mock())


def test_benchmark():
    r=c.benchmark(48,60);assert r['shape']==[48,60,3] and r['regions']==9 and r['traced_peak_bytes']>=r['input_bytes'] and r['synthetic']
