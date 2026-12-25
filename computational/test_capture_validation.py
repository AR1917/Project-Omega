import json
import numpy as np
import pytest
import capture_validation as v
from test_integrated_quality import mock
from test_fidelity import record,runner


def test_intake(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');r=v.intake(tmp_path,['a.arw'],mock(),runner(record()))
    assert r['fixtures'][0]['shape']==[32,32,3] and r['backend_injected'] and s.read_bytes()==b'fixture'
    with pytest.raises(ValueError):v.intake(tmp_path,['a.arw','a.arw'],mock(),runner(record()))


def test_geometry():
    r=v.geometry_motion((3,4),.04,.01,(500,1000),(4000,6000),(100,200,4000,2000),1)
    assert r['estimated_pixels']==5 and r['upper_pixels']==6
    with pytest.raises(ValueError):v.geometry_motion((3,4),.04,.01,(500,1000),(4000,6000),(3000,0,4000,2000))


def test_repeatability():
    frames=[]
    for n in (0,1,2):
        a=np.full((48,48,3),.4,np.float32);a[:,::2,1]=.6+n*.01;frames.append(a)
    r=v.focus_repeatability(frames,0,0);assert r['frames']==3 and all(x['relative_mad']>0 for x in r['regions'])
    with pytest.raises(ValueError):v.focus_repeatability([frames[0]]*3,0,0)


def test_lens(tmp_path):
    y,x=np.indices((64,64));paths=[]
    for n in (1.,1.1,1.2):
        a=.2+.6/(1+np.exp(-(x-.2*y-24)/n));f=tmp_path/f'{n}.npy';np.save(f,a);paths.append(f)
    identity=dict(camera='ILCE-7M2',lens='test',focal_mm=50,aperture=4,region='center')
    r=v.lens_evidence(paths,identity,.2,24);assert 0<r['median']<.5 and r['range']>0 and not r['automatic_correction']
    with pytest.raises(ValueError):v.lens_evidence([paths[0]]*3,identity,.2,24)


def test_end_to_end(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');m=tmp_path/'manifest.json';m.write_text(json.dumps(v.intake(tmp_path,['a.arw'],mock(),runner(record()))))
    r=v.end_to_end(m,tmp_path/'out',mock(),runner(record()));assert all(x['exact'] for x in r['fixtures'][0]['replays']) and not r['automatic_approval']


def test_replay_failure_not_published(tmp_path,monkeypatch):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');m=tmp_path/'manifest.json';m.write_text(json.dumps(v.intake(tmp_path,['a.arw'],mock(),runner(record()))))
    def fail(*args):raise ValueError('Replay failed')
    monkeypatch.setattr(v.c,'replay',fail)
    with pytest.raises(ValueError,match='Replay failed'):v.end_to_end(m,tmp_path/'out',mock(),runner(record()))
    assert not list((tmp_path/'out').iterdir())
