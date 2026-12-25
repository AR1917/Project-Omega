#!/usr/bin/env python3
"""Read-only Sony ILCE-7M2 4.01 development gate; never installs or downloads."""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"OM-Kamera-A7II"
MAC=ROOT/"preserved_branches/ALPHA_UNLOCKED_Mac_DEV31.zip"
MAC_SHA="64784e1569a25160334bdaef6b1a0335bbded1d75fcf01bc52a557a7ff7ca083"

def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()

def native_record(path):
    with open(path,"rb") as f: h=f.read(52)
    if len(h)<52 or h[:7]!=b"\x7fELF\x01\x01\x01": raise ValueError("not ELF32 little endian")
    t,m,v=struct.unpack_from("<HHI",h,16)
    flags=struct.unpack_from("<I",h,36)[0]
    if (t,m,v)!=(3,40,1) or flags>>24!=5: raise ValueError("not ARM EABI5 shared object")
    deps=None
    if shutil.which("readelf"):
        p=subprocess.run(["readelf","-d",str(path)],text=True,capture_output=True)
        if p.returncode==0:
            deps=[s.split("[",1)[1].split("]",1)[0] for s in p.stdout.splitlines() if "(NEEDED)" in s and "[" in s]
    return {"name":path.name,"bytes":path.stat().st_size,"sha256":digest(path),
            "format":"ELF32 little-endian ARM EABI5 ET_DYN","needed":deps,
            "runtime_verified":False,"root_component":path.name=="libomkroot.so"}

def inventory(sdk=None,gradle_home=None,java_home=None):
    sdk=Path(sdk).expanduser() if sdk else None
    gh=Path(gradle_home or Path.home()/".gradle").expanduser()
    javac=shutil.which("javac")
    jh=Path(java_home).expanduser() if java_home else (Path(javac).resolve().parents[1] if javac else None)
    java_ok=bool(jh and (jh/"bin/java").is_file() and (jh/"bin/javac").is_file() and (jh/"lib/ct.sym").is_file())
    gradle=sorted(str(p) for p in (gh/"wrapper/dists").glob("gradle-8.14.3-bin/*/gradle-8.14.3/bin/gradle") if os.access(p,os.X_OK))
    agp=sorted(str(p) for p in gh.glob("caches/modules-2/files-2.1/com.android.tools.build/gradle/8.13.2/*/gradle-8.13.2.jar"))
    platform=bool(sdk and (sdk/"platforms/android-35/android.jar").is_file())
    tools=sorted(str(p) for p in (sdk/"build-tools").glob("*") if all((p/q).is_file() for q in ("aapt2","d8","apksigner"))) if sdk else []
    records=[]; errors=[]
    for p in sorted((APP/"app/src/main/jniLibs/armeabi").glob("*.so")):
        try: records.append(native_record(p))
        except (ValueError,OSError) as e: errors.append(p.name+": "+str(e))
    names={r["name"] for r in records}
    expected={"librawcore.so","libomkheif.so","libomkroot.so"}
    checks={"full_jdk":java_ok,"gradle_8_14_3_cached":bool(gradle),"agp_8_13_2_cached":bool(agp),
        "sdk_platform_35":platform,"sdk_build_tools":bool(tools),"arm_prebuilts_inspected":names==expected and not errors,
        "mac_unchanged":MAC.is_file() and digest(MAC)==MAC_SHA}
    # Presence is necessary, not a successful Gradle build or proof of Android/API compatibility.
    return {"target":"ILCE-7M2 / 4.01","checks":checks,
            "missing":[k for k,v in checks.items() if not v],"native":records,"native_errors":errors,
            "root_component_present":any(r["root_component"] for r in records),
            "build_attempt_permitted":all(checks.values()),"apk_built":False,
            "hardware_verified":False,"install_permitted":False,
            "note":"Root library is inherited and must be isolated/reviewed before installation. No native code was loaded."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--sdk",default=os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"));p.add_argument("--gradle-home",default=os.environ.get("GRADLE_USER_HOME"));p.add_argument("--java-home",default=os.environ.get("JAVA_HOME"));a=p.parse_args()
    r=inventory(a.sdk,a.gradle_home,a.java_home);print(json.dumps(r,indent=2));return 0 if r["build_attempt_permitted"] else 2
if __name__=="__main__":sys.exit(main())
