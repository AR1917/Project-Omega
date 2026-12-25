#!/bin/sh
set -eu
cd "$(dirname "$0")"
P=OM-Kamera-A7II/app/src/main/java/com/github/ronyx2/omkamera
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
if command -v javac >/dev/null 2>&1; then
    compile_java() { javac --release 8 "$@"; }
else
    # A JRE with the compiler module but without javac or ct.sym is sufficient for
    # host regression tests only. It cannot certify Java 8 / Android API compatibility.
    printf '%s\n' 'Using JDK compiler module fallback (-source 8 -target 8); Java 8 API surface is not enforced.'
    compile_java() { java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 "$@"; }
fi
compile_java -d "$D" "$P/AlphaFocusGeometry.java" "$P/AlphaShutterGate.java" "$P/AlphaPreviewBudget.java" "$P/AlphaPortraitState.java" "$P/AlphaTimerGate.java" "$P/AlphaLimits.java" "$P/AlphaPreview.java" "$P/AlphaCinema.java" "$P/AlphaPhoto.java" "$P/AlphaFocus.java" "$P/AlphaFocusAssist.java" "$P/AlphaCapturePlan.java" "$P/AlphaQuality.java" "$P/AlphaBracket.java" "$P/AlphaStackCapture.java" "$P/AlphaAfRequest.java" "$P/AlphaNativeProbe.java" "$P/AlphaRawLifecycle.java" "$P/AlphaRawPipeline.java" "$P/AlphaSubject.java" "$P/AlphaEyeTarget.java" "$P/AlphaMotion.java" "$P/AlphaPreviewGeometry.java" "$P/AlphaPreviewGate.java" "$P/AlphaPreviewLifecycle.java" "$P/AlphaRestoreGuard.java" "$P/AlphaMultiRestore.java" "$P/AlphaPreviewPublication.java" "$P/AlphaCfaRows.java" "$P/RawFile.java" "$P/RawCore.java" "$P/RawTools.java" "$P/AlphaRgbRows.java" "$P/AlphaSensorCalibration.java" "$P/AlphaLensCalibration.java" "$P/AlphaGeometryRows.java" "$P/TiffOut.java" test_support/Log.java camera_dev/RawValidate.java tests/*.java
java -cp "$D" com.github.ronyx2.omkamera.AlphaLimitsTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaPreviewTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaCinemaTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaPhotoTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaFocusTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaFocusAssistTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaCapturePlanTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaQualityTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaBracketTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaStackCaptureTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaAfRequestTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaNativeProbeTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaRawLifecycleTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaRawPipelineTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaSubjectTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaEyeTargetTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaMotionTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaCfaRowsTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaEnhancedTiffTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaRgbRowsTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaGeometryRowsTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaPreviewGeometryTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaPreviewGateTest

java -cp "$D" com.github.ronyx2.omkamera.AlphaReliabilityTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaSprintTest
java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint2Test
java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint3Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint4Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint5Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint6Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint7Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint8Test

java -cp "$D" com.github.ronyx2.omkamera.AlphaSprint9Test
