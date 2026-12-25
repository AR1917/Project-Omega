import json
from types import SimpleNamespace
import numpy as np
import pytest
import integrated_quality as i
import precision_raw as p
import quality_workflow as q
import fidelity
from test_precision_raw import flats
from test_fidelity import record,runner


def mock():
    class Raw:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def postprocess(self,**kw):return np.full((32,32,3),30000+kw['demosaic_algorithm'],np.uint16)
    return SimpleNamespace(imread=lambda _:Raw(),DemosaicAlgorithm=SimpleNamespace(AHD=1,DCB=2),HighlightMode=SimpleNamespace(Clip=0),ColorSpace=SimpleNamespace(sRGB=1))


def test_streaming_integration(tmp_path):
    paths=[]
    for n,pair in enumerate(flats()):
        row=[]
        for j,a in enumerate(pair):
            path=tmp_path/f'{n}-{j}.npy';np.save(path,a);row.append(path)
        paths.append(row)
    s=tmp_path/'a.arw';s.write_bytes(b'fixture'); run=runner(record());capture=fidelity.capture_metadata(s,run)
    identity={k:capture[k] for k in ('camera','lens','focal_mm','aperture','iso')};identity.update(encoding='linear-sRGB',development_id='AHD/Clip/sRGB')
    r=i.streaming_evidence(paths,identity,17);assert i.verify_evidence(r,paths,identity)==r
    dest=tmp_path/'r.npz';out=q.raw_review(s,dest,backend=mock(),metadata_runner=run,calibration=(r,paths));assert out['provenance']['calibration']==r
    r['channels'][0]['shot']+=1
    with pytest.raises(ValueError):i.verify_evidence(r,paths,identity)


def test_mapped_and_provenance(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');dest=tmp_path/'r.npz';r=q.raw_review(s,dest,backend=mock(),metadata_runner=runner(record()))
    with i.mapped_bundle(dest) as (a,b,report):assert isinstance(a,np.memmap) and not a.flags.writeable and report==r
    with np.load(dest) as z:a,b=z['reference'],z['candidate']
    r['provenance']['candidate_development']['output_sha256']='0'*64;np.savez(dest,reference=a,candidate=b,report=json.dumps(r))
    with pytest.raises(ValueError,match='Development output mismatch'):
        with i.mapped_bundle(dest):pass


def test_size_and_members(tmp_path):
    a=np.full((16,16,3),.3,np.float32);dest=tmp_path/'r.npz';p.review_bundle(dest,a,a,{})
    with pytest.raises(ValueError):
        with i.mapped_bundle(dest,max_bytes=100):pass
    np.savez(dest,reference=a,candidate=a,report='{}',extra=a)
    with pytest.raises(ValueError):
        with i.mapped_bundle(dest):pass


def test_fixture_runner(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');manifest=tmp_path/'manifest.json';entry=dict(path=s.name,sha256=fidelity.digest(s),shape=[32,32,3]);manifest.write_text(json.dumps(dict(schema=1,fixtures=[entry])))
    r=i.validate_fixtures(manifest,tmp_path/'out',mock(),runner(record()));assert r['backend_injected'] and len(r['fixtures'])==1 and not r['automatic_approval'] and s.read_bytes()==b'fixture'
    entry['sha256']='0'*64;manifest.write_text(json.dumps(dict(schema=1,fixtures=[entry])))
    with pytest.raises(ValueError):i.validate_fixtures(manifest,tmp_path/'out2',mock(),runner(record()))


def test_preview():
    a=np.zeros((32,32,3),np.float32);b=a.copy();b[3,4]=1;a[3,4]=.18
    x,y=i.preview_region(a,b,4,3,8);assert x.shape==(8,8,3) and x[0,0,0]==118 and y[0,0,0]==255 and a[3,4,0]==np.float32(.18)
    with pytest.raises(ValueError):i.preview_region(a,b,32,0)


def test_fixture_shape_failure_not_published(tmp_path):
    s=tmp_path/'a.arw';s.write_bytes(b'fixture');m=tmp_path/'manifest.json';m.write_text(json.dumps(dict(schema=1,fixtures=[dict(path=s.name,sha256=fidelity.digest(s),shape=[99,32,3])])));out=tmp_path/'out'
    with pytest.raises(ValueError,match='Fixture expectation mismatch'):i.validate_fixtures(m,out,mock(),runner(record()))
    assert not list(out.iterdir())
