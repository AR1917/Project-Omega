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
trap 'rm -f "$HASH_BEFORE" "$HASH_AFTER"' EXIT

find "$IN_DIR" -maxdepth 1 -type f \( -iname "*.arw" \) | sort | xargs shasum -a 256 2>/dev/null > "$HASH_BEFORE" || true

CLASSES=$(mktemp -d)
trap 'rm -rf "$CLASSES" "$HASH_BEFORE" "$HASH_AFTER"' EXIT
javac --release 8 -Xlint:-options -sourcepath OM-Kamera-A7II/app/src/main/java -d "$CLASSES" \
    test_support/Log.java camera_dev/RawValidate.java tests/AlphaRealArwBenchmarkRunner.java

java -Xmx1024m -cp "$CLASSES" com.github.ronyx2.omkamera.AlphaRealArwBenchmarkRunner "$IN_DIR" "$OUT_DIR"

find "$IN_DIR" -maxdepth 1 -type f \( -iname "*.arw" \) | sort | xargs shasum -a 256 2>/dev/null > "$HASH_AFTER" || true
diff -u "$HASH_BEFORE" "$HASH_AFTER"
echo "ORIGINAL_ARW_INTEGRITY_VERIFIED"
