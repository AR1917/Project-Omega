# Project Omega handoff

## Repository and state

Current source is the `sprint12` Git worktree of `/workspace/ALPHA_UNLOCKED/sprint9/.git`. The portable archive at `/workspace/PROJECT_OMEGA_COMPLETE.zip` contains a complete `git bundle --all`, plus a snapshot of this worktree before the GitHub publication commit. Current development branch `alpha-dev/sprint23`. Validated checkpoint `a4840303a5ca64d6ee5f009e0b0a04e2e8118750` precedes this publication handoff commit. The working tree was clean before the portable backup. Restore the bundle into a new Git repository, then overlay `workspace/` to recover the exact snapshot including `HANDOFF.md`.

Target is Sony ILCE-7M2 firmware 4.01. Sprint 24 is active. The 1,547 requirements are in `MASTER_REQUIREMENTS.md` and `REQUIREMENT_TRACEABILITY.csv`. Read `AGENTS.md`, `PROJECT_STATE.json`, `NEXT_TASK.md`, `KNOWN_ISSUES.md`, `HARDWARE_VALIDATION.md`, and the relevant sprint release notes before changes. Historical release notes cover sprints 1–23. The current sprint is experimental desktop reconstruction and alignment.

## Architecture

`OM-Kamera-A7II/` is the Android/PMCA camera application. `computational/` contains desktop RAW processing, CFA registration, translation and fusion, synthetic benchmarks, inverse reconstruction experiments, and the handheld overlay CLI. `camera_dev/` contains RAW decoder parity checks, Android validation, regression tools and evidence. The default camera path remains conservative. Experimental desktop fusion must pass photographic quality gates before camera integration.

## Measured progress

Sprint 23 dark-burst RMS was 17.65 to 6.30 DN. Supplied-shift CFA fusion was 12.00 to 7.47 DN on its separate synthetic fixture. Automatic registration errors were 0.004–0.063 pixels in five controlled cases, with 6.03 to 5.38–5.45 DN phase RMS and 34–35% second-frame contribution. The detailed synthetic case exposed 1.47% conservative coverage and a slight RMS regression. Experimental low-band fusion changed mean RMS from 6.010 to 5.979 DN across five held-out seeds while preserving measured MTF50. A joint inverse prototype reached 4.654 DN on aligned detail but regressed to 6.527 DN under fractional shift. These datasets and metrics differ and must not be combined into one improvement claim. Full Python regression last passed 216 tests. Benchmark evidence is in `camera_dev/evidence/` and `BENCHMARK_HISTORY.json`.

Four user-supplied compressed ARW files are in `raw/`, with original hashes in `RAW_FIXTURE_MANIFEST.json`. DSC00626 and DSC00627 have full Java-to-LibRaw parity across 24,240,576 visible samples each. Their capture times differ by two seconds, but aperture and framing differ. They are suitable alignment fixtures and have no verified reconstruction ground truth. Full-resolution diagnostic TIFFs are in `diagnostics/alpha-real-pair/`. The current similarity transform yields 83.86% valid overlap. Physical camera-side validation remains pending. Do not rewrite original ARWs.

## Exact next steps

1. Measure local full-resolution feature residuals for DSC00626/27 and compare similarity, affine and homography on spatial holdouts. Measure overlap, reprojection residuals, feature spread and parallax limits.
2. Add radiometric and local sharpness confidence before any pair fusion. Different aperture and focus/blur conditions require local rejection.
3. Improve the synthetic joint CFA forward model for fractional shifts using pixel integration and a measured optical model. Compare noiseless prediction error and held-out reconstruction metrics before scaling to more frames.
4. Continue Android build and physical capability validation only under the safety rules in `AGENTS.md`. Record new evidence and update `PROJECT_STATE.json` and `NEXT_TASK.md` at checkpoints.

## Setup and restore

Install Git, Python 3.12, JDK 17, Android SDK platform 35 and Build Tools 35.0.0. On Apple Silicon macOS, set `JAVA_HOME=$(/usr/libexec/java_home -v 17)` and `ANDROID_HOME=$HOME/Library/Android/sdk`. From `workspace/`, create a Python virtual environment and run `python -m pip install -r computational/requirements.txt pytest`. Run `python -m pytest -q`. The Android project uses its included Gradle 8.14.3 wrapper. Run `cd OM-Kamera-A7II && ./gradlew --no-daemon assembleDebug test`. Dependencies require network access on first build. `camera_dev/raw_validate.sh` requires the JDK and its project decoder tools. See `camera_dev/DEVELOPMENT.md` for validation details.

For Git history, run `git clone PROJECT_OMEGA_HISTORY.bundle restored`, then select `alpha-dev/sprint23`. Copy the contents of `workspace/` into that clone. Verify the history contains checkpoint `a4840303a5ca64d6ee5f009e0b0a04e2e8118750` and inspect the latest branch head. The snapshot includes any uncommitted files present when archived. The original worktree `.git` pointer is excluded because it refers to a machine-specific path. The archive omits caches, build directories, credentials, and authentication material.

## Backup integrity

`BACKUP_MANIFEST.json` lists the SHA-256 of every archived file. Verify the ZIP with `unzip -t PROJECT_OMEGA_COMPLETE.zip`, then verify important files against the manifest. The four ARWs are unchanged bytes. The generated TIFFs are diagnostics and do not replace those sources.
