"""Read-only evidence and Android prerequisite checks; no installation or camera writes."""
import json, math, os, re, shutil, zipfile
from pathlib import Path
import numpy as np
import fidelity, precision_raw, session_evidence, camera_readiness


def strict_json(text):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError('Duplicate JSON key')
            d[k]=v
        return d
    def bad(v): raise ValueError('Nonfinite JSON')
    return json.loads(text,object_pairs_hook=pairs,parse_constant=bad)


def verify_session(root, record, runner=None):
    if type(record) is not dict or set(record)!= {'scene_attestation','captures','backend_injected','scene_verified'} or type(record['backend_injected']) is not bool or record['scene_verified'] is not False or type(record['captures']) is not list or not 3<=len(record['captures'])<=16: raise ValueError('Invalid session schema')
    for r in record['captures']:
        if type(r) is not dict or set(r)!= {'camera','lens','focal_mm','aperture','seconds','iso','sha256','path'}: raise ValueError('Invalid capture schema')
        if any(type(r[k]) is not str or not r[k].strip() for k in ('camera','lens','path','sha256')) or not re.fullmatch('[0-9a-f]{64}',r['sha256']): raise ValueError('Invalid capture identity')
        if type(r['iso']) is not int or r['iso']<=0 or any(type(r[k]) not in (float,int) or not math.isfinite(r[k]) or r[k]<=0 for k in ('focal_mm','aperture','seconds')): raise ValueError('Invalid capture numbers')
        if Path(r['path']).is_absolute() or '..' in Path(r['path']).parts: raise ValueError('Invalid relative path')
    return camera_readiness.replay_session(root,record,runner)


def patch_provenance(source, patch, roi, backend=None):
    """Re-develop original and compare exact native green-channel uint16 patch; no resampling."""
    if len(roi)!=4 or any(type(i) is not int for i in roi): raise ValueError('Integer ROI required')
    x,y,w,h=roi
    if min(x,y)<0 or min(w,h)<16 or w*h>1024**2: raise ValueError('Invalid ROI')
    before=fidelity.digest(patch)
    a,record=precision_raw.develop_record(source,backend=backend)
    if x+w>a.shape[1] or y+h>a.shape[0]: raise ValueError('ROI outside image')
    b=np.load(patch,allow_pickle=False,mmap_mode='r')
    if b.dtype!=np.uint16 or b.shape!=(h,w) or not np.array_equal(b,a[y:y+h,x:x+w,1]): raise ValueError('Patch does not match RAW development')
    if fidelity.digest(patch)!=before or fidelity.digest(source)!=record['source_sha256']: raise IOError('Evidence changed')
    return dict(development=record,roi=list(roi),channel='green',patch_sha256=before,exact=True,backend_injected=backend is not None,optical_accuracy_verified=False)


def android_inventory(root, sdk=None):
    root=Path(root).resolve(strict=True); app=root/'app/build.gradle'; build=root/'build.gradle'; wrapper=root/'gradle/wrapper/gradle-wrapper.properties'
    def extract(path,pattern):
        m=re.search(pattern,path.read_text()); return m.group(1) if m else None
    compile_sdk=extract(app,r'compileSdk\s*(?:=\s*)?(\d+)'); agp=extract(build,r"com.android.application' version '([^']+)'")
    sdk=Path(sdk or os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT') or '/nonexistent-sdk')
    jars={}
    for name in ('app/libs/openmemories-stubs.jar','app/libs/openmemories-framework.jar','gradle/wrapper/gradle-wrapper.jar'):
        p=root/name
        try:
            with zipfile.ZipFile(p) as z: ok=z.testzip() is None and any(n.endswith('.class') for n in z.namelist())
        except (OSError,zipfile.BadZipFile): ok=False
        jars[name]=dict(valid_archive=ok,sha256=fidelity.digest(p) if ok else None)
    checks=dict(java=bool(shutil.which('java')),javac=bool(shutil.which('javac')),adb=bool(shutil.which('adb')),platform=bool(compile_sdk and (sdk/'platforms'/('android-'+compile_sdk)/'android.jar').is_file()),wrapper_script=(root/'gradlew').is_file(),jars=all(v['valid_archive'] for v in jars.values()))
    return dict(compile_sdk=compile_sdk,agp=agp,gradle_distribution=extract(wrapper,r'distributionUrl=(.+)'),checks=checks,jars=jars,missing=[k for k,v in checks.items() if not v],android_build_validated=False,installation_authorized=False)
