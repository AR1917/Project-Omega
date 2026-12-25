import json, subprocess
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
import camera_readiness as r
import session_evidence as s
import capture_validation as v


def test_replay_session(tmp_path):
    paths=[]
    for i in range(3):
        p=tmp_path/f'{i}.ARW';p.write_bytes(bytes([i]));paths.append(p.name)
    def runner(*a,**kw):return SimpleNamespace(stdout=json.dumps([dict(Make='SONY',Model='ILCE-7M2',LensModel='GM II',FocalLength=50,FNumber=4,ExposureTime=.01,ISO=100)]))
    record=s.session(tmp_path,paths,'static target',runner)
    assert r.replay_session(tmp_path,record,runner)['exact']
    (tmp_path/paths[0]).write_bytes(b'changed')
    with pytest.raises(ValueError,match='replay mismatch'):r.replay_session(tmp_path,record,runner)


def test_coverage(tmp_path):
    assert r.coverage('24-70 GM II','GM II',[])['required']==100
    assert r.coverage('50 F1.8','50',[])['required']==30
    y,x=np.indices((64,64));paths=[]
    for n in (1.,1.1,1.2):
        p=tmp_path/f'{n}.npy';np.save(p,.2+.6/(1+np.exp(-(x-.2*y-24)/n)));paths.append(p)
    record=v.lens_evidence(paths,dict(camera='ILCE-7M2',lens='GM II',focal_mm=50,aperture=4,region='center'),.2,24)
    result=r.coverage('24-70 GM II','GM II',[(paths,record)])
    assert result['replayed']==1 and len(result['missing'])==99 and not result['complete']
    with pytest.raises(ValueError):r.coverage('24-70 GM II','wrong',[(paths,record)])
    with pytest.raises(ValueError):r.coverage('24-70 GM II','GM II',[(paths,record),(paths,record)])


def test_hardware_replay(tmp_path):
    p=tmp_path/'log';p.write_text('blocked')
    record=s.evidence(tmp_path,[dict(stage='android_build',path='log',outcome='blocked')])
    assert r.replay_hardware(tmp_path,record)['nonpassing']==['android_build']
    p.write_text('changed')
    with pytest.raises(ValueError):r.replay_hardware(tmp_path,record)


def test_invalid_geometry_parity(tmp_path):
    root=Path(__file__).resolve().parent.parent
    source=root/'OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera/AlphaPreviewGeometry.java'
    subprocess.run(['javac','--release','8','-d',str(tmp_path),str(source),str(root/'tests/AlphaGeometryParity.java')],check=True)
    base=[1000,500,6000,4000,0,0,4000,2000,3,4,.04,.01,1]
    for i,value in [(0,0),(4,-1),(4,2147483647),(10,0),(11,-1),(12,-1),(8,float('nan')),(8,1e308),(10,1e-320)]:
        a=base.copy();a[i]=value
        out=subprocess.check_output(['java','-cp',str(tmp_path),'com.github.ronyx2.omkamera.AlphaGeometryParity',*['NaN' if isinstance(z,float) and np.isnan(z) else str(z) for z in a]],text=True)
        assert out.strip()=='invalid'
        pw,ph,nw,nh,x,y,w,h,dx,dy,dt,exp,u=a
        with pytest.raises(ValueError):v.geometry_motion((dx,dy),dt,exp,(ph,pw),(nh,nw),(x,y,w,h),u)
