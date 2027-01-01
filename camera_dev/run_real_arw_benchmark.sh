#!/bin/sh
set -eu
if [ "$#" -lt 2 ]; then
    echo "Usage: $0 <input_arw_dir> <output_dir>"
    exit 2
fi
IN_DIR="$1"
OUT_DIR="$2"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

mkdir -p "$OUT_DIR"
HASH_BEFORE=$(mktemp)
HASH_AFTER=$(mktemp)
CLASSES=$(mktemp -d)
trap 'rm -rf "$CLASSES" "$HASH_BEFORE" "$HASH_AFTER"' EXIT

ARW_LIST=$(find "$IN_DIR" -maxdepth 1 -type f -iname "*.arw" | sort)
if [ -z "$ARW_LIST" ]; then
    echo "ERROR: No .ARW files found in $IN_DIR" >&2
    exit 1
fi
printf '%s\n' "$ARW_LIST" | xargs shasum -a 256 > "$HASH_BEFORE"

if command -v javac >/dev/null 2>&1; then
    javac --release 8 -Xlint:-options -sourcepath OM-Kamera-A7II/app/src/main/java -d "$CLASSES" \
        test_support/Log.java camera_dev/RawValidate.java tests/AlphaRealArwBenchmarkRunner.java
else
    java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -Xlint:-options \
        -sourcepath OM-Kamera-A7II/app/src/main/java -d "$CLASSES" \
        test_support/Log.java camera_dev/RawValidate.java tests/AlphaRealArwBenchmarkRunner.java
fi

java -Xmx1024m -cp "$CLASSES" com.github.ronyx2.omkamera.AlphaRealArwBenchmarkRunner "$IN_DIR" "$OUT_DIR"

printf '%s\n' "$ARW_LIST" | xargs shasum -a 256 > "$HASH_AFTER"
diff -u "$HASH_BEFORE" "$HASH_AFTER"
echo "ORIGINAL_ARW_INTEGRITY_VERIFIED"
