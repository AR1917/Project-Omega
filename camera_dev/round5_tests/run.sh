#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."

SRC="OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera"
WORK="$(mktemp -d)"

trap 'rm -rf "$WORK"' EXIT
trap 'exit 1' HUP INT TERM

mkdir "$WORK/classes"

javac -d "$WORK/classes" \
    "$SRC/AlphaRcCaptureJournal.java" \
    "$SRC/AlphaRcSessionManager.java" \
    camera_dev/round5_tests/OmegaRound5Test.java

java -cp "$WORK/classes" \
    com.github.ronyx2.omkamera.OmegaRound5Test \
    "$WORK/journal_fixture"
