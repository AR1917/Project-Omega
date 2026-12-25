# ALPHA UNLOCKED continuous development

The runner targets Sony ILCE-7M2 firmware 4.01. Each cycle uses one detached Git worktree. The runner picks the first unfinished roadmap phase, keeps an implementation attempt and its test logs together, runs host regressions and offline APK verification, then publishes a commit and a local version tag. It waits 30 seconds between cycles. Build and implementation commands can run to completion. A failed attempt is retried up to three times, with the source edits available for repair. The original checkout stays available for local work.

The Sprints 10–12 handoff includes host-verified implementations and a distinct APK for each sprint. The 4.01 camera profile, original ARW pair and camera trials were deferred. The runner resumes at the Sprint 9 RAW evidence gate, then goes through the pending Sprint 10, 11 and 12 camera trials using the application hashes pinned in the handoff. [Sprint 10](../SPRINT10_RELEASE.md) · [Sprint 11](../SPRINT11_RELEASE.md) · [Sprint 12](../SPRINT12_RELEASE.md)

Three public originals from the same model pass full decoder comparison against LibRaw. The samples cover 14-bit uncompressed and 12- and 14-bit compressed files. Their recorded firmware versions are 1.21 and 2.00. See [sample provenance](evidence/sprint9-public-samples.json) and [parity results](evidence/sprint9-public-raw-parity.json).

## Start on macOS

Clone the provided Git bundle into an empty directory and keep your existing Sprint 9 files in place. The bundle includes the baseline, the source changes, and the versioned checkpoint. If you already have your own Git checkout and intend to use it as the baseline, import the changes and run the commands from that checkout's root.

```sh
git clone -b alpha-dev/sprints-10-12 /path/to/ALPHA_UNLOCKED_SPRINTS_10_12.bundle ~/Developer/ALPHA_UNLOCKED/sprint12
cd ~/Developer/ALPHA_UNLOCKED/sprint12
export JAVA_HOME=$(/usr/libexec/java_home -v 17)
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export PATH="$JAVA_HOME/bin:$PATH"
python3.12 -m venv .venv
.venv/bin/python -m pip install pytest -r computational/requirements.txt
```

The runner uses Java 17, Gradle 8.14.3, Android platform 35, Build Tools 35.0.0, and AGP 8.13.2. Prepare the Gradle cache with an ordinary build if it is empty. Later software phases need a signed-in Codex CLI available on PATH. Service startup uses the environment exported in the shell.

```sh
(cd OM-Kamera-A7II && bash gradlew --no-daemon :app:assembleRelease :app:assembleDebug)
.venv/bin/python camera_dev/launchd_service.py start
.venv/bin/python camera_dev/development.py status
```

Use `.venv/bin/python camera_dev/development.py run` for a foreground run or `once` for one cycle. Use `launchd_service.py stop` to stop the background job. The job restarts after a process failure or on login. Both modes share the same Git lock. After three failures the runner keeps the logs and waits. Once the cause is repaired, `development.py retry` queues a retry for the active runner. New evidence for a waiting phase is picked up automatically.

State and logs live under `.alpha-dev/`. The latest validated ref is `alpha-dev/validated`. The tracked file `camera_dev/checkpoints/latest.json` on that ref lists the base commit, validation results, and artifact checksums. Each successful cycle also creates a tag such as `alpha-dev/v0001`. The unsigned release APK is the reproducibility artifact. The host-signed debug APK verifies using Android’s legacy v1 signature scheme and is kept with the build evidence. The verified package excludes the inherited root library. The launcher and network surface still require physical review before device testing under the existing [camera validation runbook](../CAMERA_VALIDATION_RUNBOOK_DEV27.md).

## Supply Sprint 9 evidence

Place untouched compressed and uncompressed ARWs from a 4.01 camera with `.alpha-inputs/sprint9-raw.json`. Paths resolve relative to the manifest. Record capture provenance including the operator, body firmware, and capture settings. Compute SHA-256 for each original with `shasum -a 256`.

```json
{
  "model": "ILCE-7M2",
  "provenance": "Operator and camera firmware, date, capture mode, ISO and exposure",
  "samples": [
    {"path": "compressed.ARW", "compression": "compressed", "sha256": "<64 hexadecimal characters>"},
    {"path": "uncompressed.ARW", "compression": "uncompressed", "sha256": "<64 hexadecimal characters>"}
  ]
}
```

The gate checks input identity, camera model, firmware metadata, compression, geometry, Bayer pattern, black and in-file white level, full decoded pixel hash, and input integrity after reading. It records operator provenance as an attestation. It exercises the Java path and LibRaw on the host.

## Later physical checks

Store `.alpha-inputs/sprint10-camera.json`, `sprint11-camera.json`, or `sprint12-camera.json` for the corresponding camera trial. Use that sprint's signed debug APK hash from `SPRINT10_CHECKPOINT.json`, `SPRINT11_CHECKPOINT.json`, or `SPRINT12_CHECKPOINT.json`. Each check needs a distinct nonempty capture or observation log and its SHA-256 hash. Record outcomes from actual camera observations.

| Sprint | Check keys |
| --- | --- |
| 10 | `launch_exit`, `native_api_availability`, `preview_timebase_geometry`, `capture_restore` |
| 11 | `sharpness_repeatability`, `paired_motion_blur_trials`, `capture_restore` |
| 12 | `paired_autofocus_trials`, `subject_tracking`, `eye_target_assistance`, `capture_restore` |

```json
{
  "model": "ILCE-7M2",
  "firmware": "4.01",
  "candidate_sha256": "<signed debug APK SHA-256>",
  "operator": "<operator name>",
  "checks": {
    "launch_exit": {"path": "launch.txt", "sha256": "<log SHA-256>", "outcome": "pass"}
  }
}
```

Use every check key listed for that sprint. For the capture comparison phases include the baseline and candidate setup, scene and motion conditions, test repetitions, measurements, failures, and restoration results. The runner verifies the hashes, coverage, and exact APK binding. The camera operator supplies the observations. The runner performs host builds, tests and development only.
