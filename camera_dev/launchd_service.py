#!/usr/bin/env python3
"""Install or stop a per-user launchd service for this Git checkout."""
import argparse
import hashlib
import os
import plistlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def launchctl(*arguments, check=True):
    return subprocess.run(["launchctl", *arguments], check=check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "stop", "status"))
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.exit(2, "This service helper requires macOS\n")

    label = "local.alpha-unlocked." + hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:12]
    domain = f"gui/{os.getuid()}"
    service = f"{domain}/{label}"
    if args.action == "status":
        return launchctl("print", service, check=False).returncode
    if args.action == "stop":
        launchctl("disable", service)
        launchctl("bootout", service, check=False)
        return 0

    agents = Path.home() / "Library/LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    log_dir = ROOT / ".alpha-dev"
    log_dir.mkdir(exist_ok=True)
    plist = agents / f"{label}.plist"
    environment = {name: os.environ[name] for name in
                   ("PATH", "JAVA_HOME", "ANDROID_HOME", "ANDROID_SDK_ROOT", "GRADLE_USER_HOME")
                   if name in os.environ}
    with plist.open("wb") as stream:
        plistlib.dump({
            "Label": label,
            "WorkingDirectory": str(ROOT),
            "ProgramArguments": [sys.executable, str(ROOT / "camera_dev/development.py"), "run"],
            "RunAtLoad": True,
            "KeepAlive": {"SuccessfulExit": False},
            "ThrottleInterval": 30,
            "EnvironmentVariables": environment,
            "StandardOutPath": str(log_dir / "service.log"),
            "StandardErrorPath": str(log_dir / "service.log"),
        }, stream)
    launchctl("enable", service)
    result = subprocess.run(["launchctl", "print", service], capture_output=True)
    if result.returncode != 0:
        launchctl("bootstrap", domain, str(plist))
    print(f"{label} is loaded. Logs: {log_dir / 'service.log'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
