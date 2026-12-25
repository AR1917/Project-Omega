#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
P="$ROOT/OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera"
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
if command -v javac >/dev/null 2>&1; then
  compile() { javac --release 8 "$@"; }
else
  compile() { java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 "$@"; }
fi
compile -d "$D" "$P/RawFile.java" "$P/RawCore.java" "$ROOT/test_support/Log.java" "$ROOT/camera_dev/RawValidate.java"
java -cp "$D" com.github.ronyx2.omkamera.RawValidate "$@"
