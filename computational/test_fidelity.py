import json
from types import SimpleNamespace
import numpy as np
import pytest
import tifffile
from PIL import ImageCms
import fidelity as f


def record(): return dict(Make='SONY',Model='ILCE-7M2',LensModel='FE 24-70mm F2.8 GM II',FocalLength=50,FNumber=5.6,ExposureTime=.01,ISO=100)
def runner(r): return lambda *a,**k: SimpleNamespace(stdout=json.dumps([r]))
def profile(c): return dict(c,schema=1,encoding='linear-sRGB',units='normalized-linear-rgb-variance',calibration_sha256='a'*64,shot=.001,read_variance=.00001)
def test_metadata(tmp_path):
    p=tmp_path/'a.ARW'; p.write_bytes(b'fixture'); c=f.capture_metadata(p,runner(record())); assert c['iso']==100 and c['sha256']==f.digest(p)
    assert p.read_bytes()==b'fixture'
@pytest.mark.parametrize('key,value',[('Model','ILCE-7M3'),('LensModel',''),('ISO',None)])
def test_bad_metadata(tmp_path,key,value):
    p=tmp_path/'a.arw'; p.write_bytes(b'x'); r=record(); r[key]=value
    with pytest.raises(ValueError): f.capture_metadata(p,runner(r))
def test_profile(tmp_path):
    p=tmp_path/'a.arw'; p.write_bytes(b'x'); c=f.capture_metadata(p,runner(record())); q=profile(c)
    assert f.validate_profile(q,c,'linear-sRGB')==(.001,.00001)
    for k,v in [('iso',200),('units','stddev'),('read_variance',-1),('calibration_sha256','unknown')]:
        with pytest.raises(ValueError): f.validate_profile(dict(q,**{k:v}),c,'linear-sRGB')
def test_tiff(tmp_path):
    a=np.arange(12*16*3,dtype=np.uint16).reshape(12,16,3); icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes(); p=tmp_path/'a.tif'
    f.export_rgb16(p,a,icc)
    with tifffile.TiffFile(p) as t: assert t.pages[0].tags[34675].value==icc and np.array_equal(t.asarray(),a)
    with pytest.raises(ValueError): f.export_rgb16(p,a,icc)
    with pytest.raises(Exception): f.export_rgb16(tmp_path/'bad.tif',a,b'bad')
    assert not (tmp_path/'bad.tif').exists()
def test_texture():
    a=np.full((32,32,3),.4,np.float32); a[:,::2]=.6; b=np.full_like(a,.5)
    r=f.texture_diagnostics(a,b,.0001,.00001,16); assert len(r)==4 and all(t['reference_signal_energy']>0 and t['candidate_observed_energy']==0 for t in r)
    assert f.texture_diagnostics(b,b,.0001,.00001)[0]['reference_signal_energy']==0
    with pytest.raises(ValueError): f.texture_diagnostics(a,b,-1,0)
def test_review(tmp_path,monkeypatch,capsys):
    s=tmp_path/'a.arw'; s.write_bytes(b'x'); c=f.capture_metadata(s,runner(record())); monkeypatch.setattr(f,'capture_metadata',lambda p:c)
    p=tmp_path/'profile.json'; p.write_text(json.dumps(profile(c))); a=tmp_path/'a.npy'; b=tmp_path/'b.npy'; np.save(a,np.full((16,16,3),.4,np.float32)); np.save(b,np.full((16,16,3),.5,np.float32))
    r=f.review(s,p,a,b,'linear-sRGB'); assert not r['automatic_approval'] and r['reference_sha256']==f.digest(a) and len(r['tiles'])==1
    monkeypatch.setattr('sys.argv',['fidelity.py',str(s),str(p),str(a),str(b),'--encoding','linear-sRGB']); f.main(); assert json.loads(capsys.readouterr().out)['experimental']
