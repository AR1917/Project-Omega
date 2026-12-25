import numpy as np, pytest, tifffile
from composition import *
def scene():
    a=np.zeros((240,360,3),np.uint16); a[60:180,120:240]=40000; return a

def test_crop_protection():
    a=scene(); info=analyze(a); info['boxes']=[(.3,.25,.7,.75,'face')]; cs=propose(a,info,'square',1,10000); assert cs and all(valid(x,360,240,info['boxes'],10000,.35) for x in cs)
def test_minimum(): assert not propose(scene(),analyze(scene()),'portrait',0,100000)
def test_export_exact(tmp_path):
    a=scene(); src=tmp_path/'a.arw'; src.write_bytes(b'original'); dest=tmp_path/'b.tif'; x=Crop(20,20,300,200); export(src,a,x,dest,min_pixels=1); assert np.array_equal(tifffile.imread(dest),a[20:220,20:320]); assert src.read_bytes()==b'original';
    with pytest.raises(ValueError): export(src,a,x,dest,min_pixels=1)
def test_rotation():
    a=scene(); b,m=straighten(a,4); assert b.dtype==a.dtype and not m.all();
    with pytest.raises(ValueError): straighten(a,45)
def test_perspective():
    b=perspective(scene(),[(.05,.05),(.95,.05),(.95,.95),(.05,.95)]); assert b.dtype==np.uint16 and b.size<scene().size
    with pytest.raises(ValueError): perspective(scene(),[(0,0),(1,1),(1,0),(0,1)])
def test_preferences(tmp_path):
    p=tmp_path/'pref.json'; assert preferences(p)=={}; assert preferences(p,'golden')['golden']==1; assert preferences(p)['golden']==1
def test_batch(tmp_path):
    inp=tmp_path/'in'; inp.mkdir(); out=tmp_path/'out'; tifffile.imwrite(inp/'a.tif',scene()); batch(inp,out,min_pixels=1); batch(inp,out,min_pixels=1); assert len(list(out.iterdir()))==1

def test_default_retains_all_pixels():
    a=scene(); cs=propose(a,analyze(a),min_pixels=1)
    assert cs and all((x.x,x.y,x.w,x.h)==(0,0,360,240) for x in cs)

def test_default_refuses_resolution_losing_format():
    a=scene(); assert not propose(a,analyze(a),'square',min_pixels=1)

def test_export_verification_failure(tmp_path,monkeypatch):
    a=scene(); src=tmp_path/'a.arw'; src.write_bytes(b'original'); dest=tmp_path/'b.tif'
    monkeypatch.setattr(tifffile,'memmap',lambda *args,**kwargs: np.zeros_like(a))
    with pytest.raises(IOError): export(src,a,Crop(0,0,360,240),dest,min_pixels=1)
    assert not dest.exists() and src.read_bytes()==b'original' and list(tmp_path.iterdir())==[src]
