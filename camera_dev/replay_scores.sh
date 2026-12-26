#!/usr/bin/env bash
# Compare identical scoring trials against the actual Sprint 21 code in local Git history.
set -euo pipefail
cd "$(dirname "$0")/.."
raw=${1:?Pass the directory with the three files in camera_dev/evidence/sprint9-public-samples.json}
base=afb16d242638ecd6bf38989bb58be2961a009a1d
source_dir=OM-Kamera-A7II/app/src/main/java
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git archive "$base" "$source_dir" | tar -x -C "$temp"
inputs=("$raw/851.arw" "$raw/967.arw" "$raw/968.arw")
run_replay() {
    local name=$1 sources=$2
    mkdir "$temp/$name"
    javac --release 8 -sourcepath "$sources" -d "$temp/$name" test_support/Log.java camera_dev/DetailReplay.java
    echo "$name"
    java -Xmx24m -cp "$temp/$name" com.github.ronyx2.omkamera.DetailReplay "${inputs[@]}"
}
run_replay sprint21 "$temp/$source_dir"
run_replay current "$source_dir"
javac --release 8 -sourcepath "$source_dir" -d "$temp/current" test_support/Log.java camera_dev/AlignmentReplay.java
java -Xmx24m -cp "$temp/current" com.github.ronyx2.omkamera.AlignmentReplay "${inputs[@]}"
