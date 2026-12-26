#!/usr/bin/env python3
"""Generate concise, reproducible project inventory from the current checkout."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
files=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
java=[p for p in files if p.endswith('.java') and '/main/java/' in p]
checks=[p for p in files if p.endswith('Test.java')]
checkpoint=sorted(ROOT.glob('SPRINT*_CHECKPOINT.json'))
state={'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
       'android_sources':len(java),'java_test_suites':len(checks),'sprint_checkpoints':[p.name for p in checkpoint],
       'dependencies':{'gradle_wrapper_sha256':hashlib.sha256((ROOT/'OM-Kamera-A7II/gradle/wrapper/gradle-wrapper.jar').read_bytes()).hexdigest(),
                       'compile_jars':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'OM-Kamera-A7II/app/libs').glob('*.jar'))}},
       'host_features':['RAW decoder','DNG export','guarded RAW Mean','small even-pixel translation','transient impulse rejection','exposure matching','merge reports','preview sharpness and motion guidance','autofocus and eye guidance'],
       'physical_status':'pending'}
print(json.dumps(state,indent=2))
