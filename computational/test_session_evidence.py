import json, subprocess, shutil
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
import session_evidence as s
import capture_validation as v


def test_session(tmp_path):
    for i in range(3): (tmp_path/f'{i}.ARW').write_bytes(bytes([i]))
    tags=dict(Make='SONY',Model='ILCE-7M2',LensModel='GM II',FocalLength=50,FNumber=4,ExposureTime=.01,ISO=100)
    def runner(*a,**kw): return SimpleNamespace(stdout=json.dumps([tags]))
    paths=[f'{i}.ARW' for i in range(3)]
    assert len(s.session(tmp_path,paths,'static target',runner)['captures'])==3
    with pytest.raises(ValueError,match='Duplicate'): s.session(tmp_path,[paths[0]]*3,'target',runner)
    def mismatch(args,**kw): return SimpleNamespace(stdout=json.dumps([dict(tags,ISO=200 if args[-1].endswith('2.ARW') else 100)]))
    with pytest.raises(ValueError,match='mismatch'): s.session(tmp_path,paths,'target',mismatch)


def test_regions():
    a=np.random.default_rng(1).uniform(.2,.8,(300,300,3)).astype(np.float32); b=a.copy()
    assert s.regional_alignment(a,b)['passed']
    b[:96,:96]=np.roll(b[:96,:96],4,axis=1)
    r=s.regional_alignment(a,b); assert not r['passed'] and sum(x['passed'] for x in r['regions'])==4


def test_uncertainty(tmp_path):
    y,x=np.indices((64,64)); paths=[]
    for n in (1.,1.1,1.2):
        p=tmp_path/f'{n}.npy';np.save(p,.2+.6/(1+np.exp(-(x-.2*y-24)/n)));paths.append(p)
    r=v.lens_evidence(paths,dict(camera='ILCE-7M2',lens='test',focal_mm=50,aperture=4,region='center'),.2,24)
    u=s.optical_uncertainty(paths,r); assert u['sample_sd']>0 and u['confidence_interval'] is None
    r['median']+=.01
    with pytest.raises(ValueError):s.optical_uncertainty(paths,r)


def test_evidence(tmp_path):
    (tmp_path/'log').write_text('operator log')
    e=dict(stage='android_build',path='log',outcome='pass');r=s.evidence(tmp_path,[e]);assert not r['hardware_validated'] and len(r['missing'])==5
    with pytest.raises(ValueError):s.evidence(tmp_path,[e,e])
    (tmp_path.parent/'outside').write_text('outside fixture')
    with pytest.raises(ValueError):s.evidence(tmp_path,[dict(e,path='../outside')])


def test_java_parity(tmp_path):
    root=Path(__file__).resolve().parent.parent
    source=root/'OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewGeometry.java'
    subprocess.run(['javac','--release','8','-d',str(tmp_path),str(source),str(root/'tests/AlphaGeometryParity.java')],check=True)
    for pw,ph,w,h,dx,dy,dt,exp,u in [(1000,500,4000,2000,3,4,.04,.01,1),(640,480,5000,3000,-2,7,.1,.02,.2),(800,600,6000,4000,0,0,.03,.005,0)]:
        args=[pw,ph,6000,4000,0,0,w,h,dx,dy,dt,exp,u]
        out=subprocess.check_output(['java','-cp',str(tmp_path),'com.github.ronyx2.omkamera.AlphaGeometryParity',*map(str,args)],text=True)
        r=v.geometry_motion((dx,dy),dt,exp,(ph,pw),(4000,6000),(0,0,w,h),u)
        assert np.allclose(list(map(float,out.split())),[r['estimated_pixels'],r['upper_pixels']],rtol=1e-12,atol=1e-12)
