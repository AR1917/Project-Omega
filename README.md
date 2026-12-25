# ALPHA UNLOCKED — v0.3 camera-app source candidate

The host-verified releases cover [Sprint 10](SPRINT10_RELEASE.md), [Sprint 11](SPRINT11_RELEASE.md), and [Sprint 12](SPRINT12_RELEASE.md). The [continuous development setup](camera_dev/DEVELOPMENT.md) describes the remaining 4.01 evidence requirements. The notes below describe the original source candidate.

Target: ILCE-7M2 body firmware 4.01 exclusively. This is a modified OM Kamera 0.18.4 source tree (MIT license, original copyright and license retained), not firmware and not an APK. Upstream ZIP SHA256: 5cd26005dc42384025cb3e486fa6d630b27a75c6fd28a9d7810db8219124a05c. The source archive was user-supplied; no independent commit or build provenance available. Original source files and prebuilt native dependencies are included unchanged except the files listed below.

Changes:
- New AlphaLimits pure Java helpers: model/version guard, ISO quantization within user limits, RGB near-clip detection using preview color channels, zebra-first overlay precedence.
- AutoIso.java: reject empty eligible ISO range, select only an ISO inside selected min/max even when camera reports sparse steps; report failed writes instead of claiming requested value.
- LiveAnalysis.java and Ui.java: 100+ Zebra becomes RGB clip preview (a single channel >=254), other thresholds retain luma semantics. Zebra preserves its stripe/gap pattern instead of being overwritten by peaking. This is processed live-view JPEG, not RAW clipping.
- MainActivity.java: reject wrong device/model/version before initializing preview; lifecycle guards for rejected startup.
- app/build.gradle and app_name: separate applicationId and label (Alpha A7II), no overwrite of original OM Kamera intended. AppListReceiver disabled in manifest to avoid automatic launch. Other inherited code remains and has not been reviewed comprehensively.
- No sensor or encoder patches, no modification of autofocus algorithm, no claim of increasing autofocus speed, no higher bitrate, no 4K, no Open Gate.

Testing: AlphaLimits compiled to Java 8 class format using Java 21 compiler with -source 8 -target 8; 14 assertions passed. Compiler lacks Java 8 boot classpath in this environment; Android SDK build has not been run. No physical camera test. Sony installer compatibility of new package ID unknown.

## Build on Mac
1. Install prerequisites using the instructions in chat. Set JAVA_HOME to JDK17. Install Android platform 35 and build-tools 35.0.0. The app uses the supplied Gradle 8.14.3 wrapper, AGP 8.13.2. It needs online dependency downloads. Upstream includes prebuilt libraries, no NDK required for initial build.
2. In Terminal, from the extracted folder:
   ```sh
   cd OM-Kamera-A7II
   export JAVA_HOME=$(/usr/libexec/java_home -v 17)
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export ANDROID_SDK_ROOT="$ANDROID_HOME"
   chmod +x gradlew
   ./gradlew --no-daemon assembleDebug
   ```
   Send the build output if errors occur. Expected output app/build/outputs/apk/debug/app-debug.apk. Do not install this candidate yet; first share APK/build result for inspection.
3. Before hardware testing, confirm camera version, fully charged battery, spare SD, backup, and stock operation. Test one change at a time, no root, no ADB-over-network, no native patches in this test. Avoid automatic launch. Uninstall through camera app management if needed.

## Source research findings
- A7hacks explicitly targets ILCE-7M2 4.01 and has previously bricked developer hardware. Its native helpers require Zig, Android SDK 37/NDK and four submodules missing from source ZIP (OpenMemories-Platform, dropbear, openssh-portable, busybox). No A7hacks build attempted. No INI included for deployment; the old v0.1 omitted newer shutdown/osd switches, with shutdown default on.
- OM Kamera upstream lists a7 II 4.01 as tested; custom changes above are not hardware tested. Ordinary apps still have risk.
- Original A7S Open Gate test author confirms cropped 3:2 squeezed into 1920x1080, no full sensor; full-height experiments froze their camera. The A7S model/version/address plan is not transferable. Do not run its helper on the a7 II.
- PMCA-RE, OpenMemories Framework/Tweak and fwtool source archives unpacked and inspected for build entrypoints and provenance. Do not run firmware-writing or root/debug procedures.

Latest release: see RELEASE_v1.0-RC1.md; historical instructions above remain for build setup.

## RC2
See RELEASE_v1.0-RC2.md for quality-first capture advice and remaining gates.

## DEV13: Composition Studio (desktop)
See [RELEASE_2_0_DEV13.md](RELEASE_2_0_DEV13.md) for setup, usage, implementation coverage and release gates. Launch `python computational/composition_gui.py` after installing computational requirements. Batch proposals: `python computational/composition.py --help`. This is a development build, not a production-certified release.

## DEV16: RAW evaluation
See [RELEASE_2_0_DEV16.md](RELEASE_2_0_DEV16.md) and DEVELOPMENT_CHECKPOINT.json.

## DEV19: Photographic fidelity review
See [RELEASE_2_0_DEV19.md](RELEASE_2_0_DEV19.md) and `python computational/fidelity.py --help`.
