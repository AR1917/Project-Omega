#!/usr/bin/env python3
"""Build two clean APKs on the same host and verify the Android 2.3+ artifact."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from preflight import digest, inventory

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "OM-Kamera-A7II"
OUTPUT = APP / "app/build/outputs/apk"
EXPECTED_LIBS = {"lib/armeabi/libomkheif.so", "lib/armeabi/librawcore.so"}
GRADLE = ["bash", "gradlew", "--offline", "--no-daemon", "--console=plain",
          "--no-build-cache", "--no-configuration-cache"]


def run(command, log, cwd=APP):
    print(f"Running {log.name}", flush=True)
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"{log.name} failed with exit status {result.returncode}")


def verify_archive(apk):
    with zipfile.ZipFile(apk) as archive:
        entries = archive.namelist()
        if len(entries) != len(set(entries)) or archive.testzip() is not None:
            raise ValueError(f"Invalid or duplicate ZIP entries in {apk.name}")
        if not {"AndroidManifest.xml", "classes.dex", "resources.arsc"}.issubset(entries):
            raise ValueError(f"Missing required APK entries in {apk.name}")
        if {name for name in entries if name.startswith("lib/")} != EXPECTED_LIBS:
            raise ValueError(f"Unexpected packaged libraries in {apk.name}")
        native = {}
        for name in sorted(EXPECTED_LIBS):
            actual = hashlib.sha256(archive.read(name)).hexdigest()
            source = APP / "app/src/main/jniLibs" / name.removeprefix("lib/")
            if actual != digest(source):
                raise ValueError(f"Packaged {name} differs from the inherited prebuilt")
            native[name] = actual
        return native


def inspect_manifest(aapt, apk, log):
    run([aapt, "dump", "xmltree", apk, "AndroidManifest.xml"], log)
    manifest = log.read_text()
    identity = [
        r'A: package="com\.github\.ronyx2\.omkamera\.a7ii"',
        r'android:minSdkVersion\([^)]*\)=\(type 0x10\)0xa\s*$',
        r'android:targetSdkVersion\([^)]*\)=\(type 0x10\)0xa\s*$',
        r'android:compileSdkVersion\([^)]*\)=\(type 0x10\)0x23\s*$',
        r'android:name\([^)]*\)="com\.github\.ronyx2\.omkamera\.MainActivity"',
    ]
    if any(not re.search(field, manifest, re.MULTILINE) for field in identity):
        raise ValueError(f"Unexpected package, SDK level or launch activity in {apk.name}")


def build(evidence):
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    java_home = os.environ.get("JAVA_HOME")
    preflight = inventory(sdk, os.environ.get("GRADLE_USER_HOME"), java_home)
    (evidence / "preflight.json").write_text(json.dumps(preflight, indent=2) + "\n")
    tools = Path(sdk or ".") / "build-tools/35.0.0"
    if preflight["missing"] or not all((tools / name).is_file() for name in ("aapt", "apksigner", "zipalign")):
        raise RuntimeError("Toolchain preflight failed. See preflight.json and require Build Tools 35.0.0")
    java = str(Path(java_home) / "bin/java") if java_home else "java"
    run([java, "-version"], evidence / "java-version.log")
    if not re.search(r'version "17[."]', (evidence / "java-version.log").read_text()):
        raise RuntimeError("Use JDK 17 for the reproducibility check")
    run([*GRADLE, "--version"], evidence / "gradle-version.log")
    run([*GRADLE, ":app:dependencies", "--configuration", "releaseRuntimeClasspath"],
        evidence / "dependencies.log")

    unsigned = OUTPUT / "release/app-release-unsigned.apk"
    debug = OUTPUT / "debug/app-debug.apk"
    run([*GRADLE, "clean", ":app:assembleRelease"], evidence / "build-1.log")
    first = digest(unsigned)
    run([*GRADLE, "clean", ":app:assembleRelease", ":app:assembleDebug"], evidence / "build-2.log")
    second = digest(unsigned)
    if first != second:
        raise ValueError(f"Unsigned clean APKs differ: {first} and {second}")

    native = verify_archive(unsigned)
    verify_archive(debug)
    inspect_manifest(tools / "aapt", unsigned, evidence / "manifest-release.log")
    inspect_manifest(tools / "aapt", debug, evidence / "manifest-debug.log")
    run([tools / "zipalign", "-c", "4", unsigned], evidence / "zipalign-release.log")
    run([tools / "zipalign", "-c", "4", debug], evidence / "zipalign-debug.log")
    signature = evidence / "apk-signature.log"
    run([tools / "apksigner", "verify", "--min-sdk-version", "10", "--verbose",
         "--print-certs", debug], signature)
    details = signature.read_text()
    cert = re.search(r"certificate SHA-256 digest: ([0-9a-f]{64})", details)
    if "Verified using v1 scheme (JAR signing): true" not in details or cert is None:
        raise ValueError("Missing Android legacy v1 signature or signer fingerprint")

    shutil.copyfile(unsigned, evidence / unsigned.name)
    shutil.copyfile(debug, evidence / debug.name)
    return {
        "host": {"system": platform.system(), "architecture": platform.machine()},
        "toolchain": {
            "java": "17", "gradle": "8.14.3", "agp": "8.13.2", "build_tools": "35.0.0",
            "android_platform_sha256": digest(Path(sdk) / "platforms/android-35/android.jar"),
        },
        "compile_dependencies_sha256": {
            jar.name: digest(jar) for jar in sorted((APP / "app/libs").glob("*.jar"))
        },
        "unsigned_sha256": second,
        "signed_debug_sha256": digest(debug),
        "debug_signer_certificate_sha256": cert.group(1),
        "unsigned_clean_builds_identical": True,
        "native": native,
        "device_compatibility_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    try:
        report = build(evidence)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        parser.exit(1, f"APK verification failed: {error}\n")
    (evidence / "apk.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
