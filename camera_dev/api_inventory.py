#!/usr/bin/env python3
"""Inspect declared JVM method/field descriptors without loading Sony classes."""
import argparse, hashlib, json, struct, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STUB=ROOT/"OM-Kamera-A7II/app/libs/openmemories-stubs.jar"
# Check exactly the descriptors used by the experimental adapter and current focus diagnostics.
SPEC={
 "com/sony/scalar/hardware/CameraSequence": [("method","open","(Lcom/sony/scalar/hardware/CameraEx;)Lcom/sony/scalar/hardware/CameraSequence;"),("method","storeImage","(Lcom/sony/scalar/hardware/CameraSequence$RawData;Z)V"),("method","release","()V")],
 "com/sony/scalar/hardware/CameraSequence$BaseDevelopFilter":[("method","addSource","(Lcom/sony/scalar/hardware/CameraSequence$RawData;Z)V"),("method","execute","()Z"),("method","getNumberOfOutputs","()I")],
 "com/sony/scalar/hardware/CameraSequence$RawData":[("method","getRawDataInfo","()Lcom/sony/scalar/hardware/CameraSequence$RawDataInfo;")],
 "com/sony/scalar/hardware/CameraSequence$RawDataInfo":[("field","validSizeX","I"),("field","validSizeY","I"),("field","firstColor","I")],
 "com/sony/scalar/hardware/CameraEx":[("method","getLensInfo","()Lcom/sony/scalar/hardware/CameraEx$LensInfo;"),("method","setTrackingFocusListener","(Lcom/sony/scalar/hardware/CameraEx$TrackingFocusListener;)V")],
 "com/sony/scalar/hardware/CameraEx$LensInfo":[("field","LensId","J"),("field","LensName","Ljava/lang/String;")],
}
def members(data):
    p=0
    def take(n):
        nonlocal p
        if n<0 or p+n>len(data):raise ValueError("truncated class")
        x=data[p:p+n];p+=n;return x
    def u1():return take(1)[0]
    def u2():return struct.unpack(">H",take(2))[0]
    def u4():return struct.unpack(">I",take(4))[0]
    if u4()!=0xcafebabe:raise ValueError("not class")
    take(4); count=u2(); cp={}; classes={}; i=1
    while i<count:
        tag=u1()
        if tag==1:cp[i]=take(u2()).decode("utf-8","replace")
        elif tag in (3,4):take(4)
        elif tag in (5,6):take(8);i+=1
        elif tag==7:classes[i]=u2()
        elif tag in (8,16,19,20):take(2)
        elif tag in (9,10,11,12,17,18):take(4)
        elif tag==15:take(3)
        else:raise ValueError("unknown constant pool tag")
        i+=1
    take(2);u2();super_index=u2();parents=([cp[classes[super_index]]] if super_index else [])
    parents.extend(cp[classes[u2()]] for _ in range(u2()))
    out=set()
    for kind in ("field","method"):
        for _ in range(u2()):
            access=u2();name=cp[u2()];desc=cp[u2()]
            if access&1:out.add((kind,name,desc))
            for _ in range(u2()):take(2);take(u4())
    return out,parents
def audit(path):
    results=[]
    with zipfile.ZipFile(path) as z:
        def lookup(owner, member, seen):
            if owner in seen:return None
            seen.add(owner)
            try: m,parents=members(z.read(owner+".class"))
            except KeyError:return None
            if member in m:return owner
            for parent in parents:
                found=lookup(parent,member,seen)
                if found:return found
            return None
        for owner,entries in SPEC.items():
            for k,n,d in entries:
                where=lookup(owner,(k,n,d),set())
                results.append({"owner":owner,"kind":k,"name":n,"descriptor":d,"declared_directly":where==owner,"declared_in":where})
    return {"archive":str(path),"sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),"checks":results,
            "runtime_verified":False,"note":"Public declarations, including inherited declarations resolved within this archive. No proof of device API presence or behavior."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("jar",nargs="?",type=Path,default=STUB); a=p.parse_args(); print(json.dumps(audit(a.jar),indent=2))
