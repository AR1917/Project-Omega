import numpy as np
import pytest
import optical_validation as o
import capture_validation as v


def test_protocol():
    r=o.protocol('24-70 GM II');assert len(r['series'])==20 and sum(x['repeats'] for x in r['series'])==60
    assert len(o.protocol('50 F1.8')['series'])==6
    with pytest.raises(ValueError):o.protocol('unknown')


def frames():
    rng=np.random.default_rng(42); a=rng.uniform(.2,.8,(96,96,3)).astype(np.float32)
    return [a,a*.99,a*.98]


def test_alignment():
    a,b,_=frames();assert o.alignment(a,b)['passed'];assert not o.alignment(a,np.roll(a,3,axis=1))['passed']
    with pytest.raises(ValueError):o.alignment(np.ones_like(a),np.ones_like(a))


def test_guarded_repeatability():
    a,b,c=frames();assert o.guarded_repeatability([a,b,c],0,0)['frames']==3
    with pytest.raises(ValueError,match='alignment'):o.guarded_repeatability([a,b,np.roll(c,4,axis=0)],0,0)


def test_replay(tmp_path):
    y,x=np.indices((64,64));paths=[]
    for n in (1.,1.1,1.2):
        f=tmp_path/f'{n}.npy';np.save(f,.2+.6/(1+np.exp(-(x-.2*y-24)/n)));paths.append(f)
    r=v.lens_evidence(paths,dict(camera='ILCE-7M2',lens='test',focal_mm=50,aperture=4,region='center'),.2,24)
    assert o.replay_lens(paths,r)['exact'];r['median']+=.01
    with pytest.raises(ValueError,match='mismatch'):o.replay_lens(paths,r)


def test_readiness(tmp_path):
    (tmp_path/'a.ARW').write_bytes(b'fixture');(tmp_path/'b.arw').write_bytes(b'fixture');(tmp_path/'link.arw').symlink_to(tmp_path/'a.ARW')
    r=o.readiness(tmp_path);assert len(r['fixtures'])==2 and r['distinct_fixtures']==1 and not r['physical_camera_validated']
