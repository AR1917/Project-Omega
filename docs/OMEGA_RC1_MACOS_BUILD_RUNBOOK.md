# OMEGA_A7II_RC1 Local macOS Build & Signing Runbook

Because `repo.maven.apache.org` returned HTTP 429 in the cloud VM, run the final APK build on your local macOS checkout:

```bash
cd ~/Developer/Project-Omega
git fetch origin
git checkout dev/camera-release-candidate
git pull origin dev/camera-release-candidate

# 1. Verify host gates
sh camera_dev/pre_push_check.sh

# 2. Build & lint APK
cd OM-Kamera-A7II
bash gradlew lintDebug assembleDebug

# 3. Inspect APK & compute SHA-256
ls -lh app/build/outputs/apk/debug/app-debug.apk
shasum -a 256 app/build/outputs/apk/debug/app-debug.apk
```
