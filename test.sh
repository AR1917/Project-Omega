#!/bin/sh
set -eu
cd "$(dirname "$0")"
sources=OM-Kamera-A7II/app/src/main/java
classes=$(mktemp -d)
trap 'rm -rf "$classes"' EXIT
if command -v javac >/dev/null 2>&1; then
    compile_java() { javac --release 8 -Xlint:-options "$@"; }
else
    printf '%s\n' 'Using JDK compiler module fallback (-source 8 -target 8); Java 8 API surface is not enforced.'
    compile_java() { java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -Xlint:-options "$@"; }
fi
compile_java -sourcepath "$sources" -d "$classes" test_support/Log.java camera_dev/RawValidate.java tests/*.java
for test in tests/*Test.java; do
    name=${test##*/}
    java -cp "$classes" "com.github.ronyx2.omkamera.${name%.java}"
done
