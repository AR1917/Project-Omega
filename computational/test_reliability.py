import json
from pathlib import Path
import numpy as np
import pytest
import reliability as r
import session_evidence as s
import precision_raw as p
from test_integrated_quality import mock
from test_fidelity import record,runner


def test_strict_json():
    assert r.strict_json('{"a":1}')=={'a':1}
    for x in ('{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}'):
        with pytest.raises(ValueError):r.strict_json(x)


def test_schema(tmp_path):
    paths=[]
    for i in range(3):
        f=tmp_path/f'{i}.arw';f.write_bytes(bytes([i]));paths.append(f.name)
    run=runner(record()); spec=s.session(tmp_path,paths,'target',run)
    assert r.verify_session(tmp_path,spec,run)['exact']
    spec['captures'][0]['iso']=True
    with pytest.raises(ValueError):r.verify_session(tmp_path,spec,run)


def test_patch(tmp_path):
    f=tmp_path/'a.arw';f.write_bytes(b'fixture'); a,_=p.develop_record(f,backend=mock()); q=tmp_path/'p.npy';np.save(q,a[:16,:16,1]);
    assert r.patch_provenance(f,q,[0,0,16,16],mock())['exact']
    b=a[:16,:16,1].copy();b[0,0]^=1;np.save(q,b)
    with pytest.raises(ValueError):r.patch_provenance(f,q,[0,0,16,16],mock())


def test_inventory(tmp_path):
    root=Path(__file__).resolve().parent.parent/'OM-Kamera-A7II'; x=r.android_inventory(root,tmp_path)
    assert x['compile_sdk']=='35' and x['checks']['jars'] and not x['checks']['platform'] and not x['android_build_validated']
