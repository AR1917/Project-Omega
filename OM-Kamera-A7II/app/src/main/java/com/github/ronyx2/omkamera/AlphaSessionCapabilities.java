package com.github.ronyx2.omkamera;

import java.util.EnumMap;
import java.util.Map;

/** Evidence from successful calls already made by the current camera session. */
final class AlphaSessionCapabilities {
    enum Feature {
        PREVIEW("JPEG preview"), FOCUS_AREAS("Focus areas"), FACES("Face listener"),
        EYES("Eye landmarks"), FRAME_INFO("Frame metadata"), RAW_FILTER("Native RAW filter");

        final String label;

        Feature(String label) {
            this.label = label;
        }
    }

    enum Observation {
        UNSEEN("Awaiting observation"),
        REGISTERED("Listener registered"),
        OBSERVED("Response observed");

        final String label;

        Observation(String label) {
            this.label = label;
        }
    }

    private final EnumMap<Feature, Observation> observations = new EnumMap<Feature, Observation>(Feature.class);
    private Object owner;

    synchronized void open(Object source) {
        if (source == null) {
            throw new IllegalArgumentException("Missing camera session");
        }
        owner = source;
        observations.clear();
    }

    synchronized void close() {
        owner = null;
        observations.clear();
    }

    synchronized void record(Object source, Feature feature, Observation observation) {
        if (source == null || owner != source) {
            return;
        }
        Observation older = observations.get(feature);
        if (older == null || observation.ordinal() > older.ordinal()) {
            observations.put(feature, observation);
        }
    }

    synchronized Map<Feature, Observation> snapshot() {
        Map<Feature, Observation> snapshot = new EnumMap<Feature, Observation>(Feature.class);
        for (Feature feature : Feature.values()) {
            Observation observation = observations.get(feature);
            snapshot.put(feature, observation == null ? Observation.UNSEEN : observation);
        }
        return snapshot;
    }

    static Map<Feature, String> declarations(ClassLoader loader) {
        String camera = "com.sony.scalar.hardware.CameraEx";
        String sequence = "com.sony.scalar.hardware.CameraSequence";
        String face = "com.sony.scalar.meta.FaceInfo";
        String frameInfo = sequence + "$PreviewSequenceFrameInfo";
        Map<Feature, String> signatures = new EnumMap<Feature, String>(Feature.class);
        signatures.put(Feature.PREVIEW, firstProblem(
                AlphaNativeProbe.method(loader, sequence, "open", sequence, camera),
                AlphaNativeProbe.method(loader, sequence, "getPreviewSequenceFrames",
                        "[Lcom.sony.scalar.hardware.DeviceMemory;", "int"),
                AlphaNativeProbe.method(loader, "com.sony.scalar.hardware.DeviceBuffer",
                        "read", "int", "java.nio.ByteBuffer", "int", "int")));
        signatures.put(Feature.FOCUS_AREAS, AlphaNativeProbe.method(loader, camera, "getFocusAreaInfos",
                "[Lcom.sony.scalar.hardware.CameraEx$FocusAreaInfos;", "int"));
        signatures.put(Feature.FACES, AlphaNativeProbe.method(loader, camera, "setFaceDetectionListener",
                "void", camera + "$FaceDetectionListener"));
        signatures.put(Feature.EYES, firstProblem(
                AlphaNativeProbe.field(loader, face, "leftEye", "android.graphics.Point"),
                AlphaNativeProbe.field(loader, face, "rightEye", "android.graphics.Point")));
        signatures.put(Feature.FRAME_INFO, firstProblem(
                AlphaNativeProbe.method(loader, sequence, "getPreviewSequenceFrameInfo", frameInfo),
                AlphaNativeProbe.field(loader, frameInfo, "detailData", "[B")));
        signatures.put(Feature.RAW_FILTER, AlphaNativeProbe.method(loader, sequence + "$BaseDevelopFilter",
                "addSource", "void", sequence + "$RawData"));
        return signatures;
    }

    private static String firstProblem(String... declarations) {
        for (String declaration : declarations) {
            if (!"declared".equals(declaration)) {
                return declaration;
            }
        }
        return "declared";
    }
}
