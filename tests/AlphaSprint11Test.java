package com.github.ronyx2.omkamera;

import java.util.Arrays;
import java.util.Random;

public final class AlphaSprint11Test {
    private static final int SIDE = 128;

    private static void check(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    private static int gray(int level) {
        return level * 0x010101;
    }

    private static int[] step(boolean blurred) {
        int[] pixels = new int[SIDE * SIDE];
        for (int y = 0; y < SIDE; y++) {
            for (int x = 0; x < SIDE; x++) {
                int level = blurred ? 32 + Math.max(0, Math.min(160, 16 * (x - 59)))
                        : x < SIDE / 2 ? 32 : 192;
                pixels[y * SIDE + x] = gray(level);
            }
        }
        return pixels;
    }

    private static int[] translate(int[] source, int dx, int dy, int offset) {
        int[] translated = new int[source.length];
        for (int y = 0; y < SIDE; y++) {
            for (int x = 0; x < SIDE; x++) {
                int u = Math.max(0, Math.min(SIDE - 1, x - dx));
                int v = Math.max(0, Math.min(SIDE - 1, y - dy));
                translated[y * SIDE + x] = gray((source[v * SIDE + u] & 255) + offset);
            }
        }
        return translated;
    }

    public static void main(String[] args) {
        int sharp = AlphaSharpness.measure(step(false), SIDE, SIDE);
        int blurred = AlphaSharpness.measure(step(true), SIDE, SIDE);
        check(sharp > blurred && blurred > 0, "Sharp edge should outscore blurred edge");
        check(sharp == AlphaSharpness.measure(step(false), SIDE, SIDE), "Repeated sharpness reading");
        check(AlphaSharpness.measure(new int[SIDE * SIDE], SIDE, SIDE) == -1, "Blank preview");

        int[] source = new int[SIDE * SIDE];
        Random random = new Random(711);
        for (int i = 0; i < source.length; i++) {
            source[i] = gray(32 + random.nextInt(150));
        }
        AlphaPreviewMotion shift = AlphaPreviewMotion.measure(source, translate(source, 3, -2, 0), SIDE, SIDE);
        check(shift != null && shift.dx == 3 && shift.dy == -2 && shift.moving(), "Known displacement");
        shift = AlphaPreviewMotion.measure(source, translate(source, -4, 1, 15), SIDE, SIDE);
        check(shift != null && shift.dx == -4 && shift.dy == 1, "Uniform brightness change");
        AlphaPreviewMotion still = AlphaPreviewMotion.measure(source, translate(source, 0, 0, 15), SIDE, SIDE);
        check(still != null && !still.moving(), "Brightness change alone is not displacement");
        check(AlphaPreviewMotion.measure(source, translate(source, 6, 0, 0), SIDE, SIDE) == null, "Search boundary");
        int[] blank = new int[source.length];
        Arrays.fill(blank, gray(90));
        check(AlphaPreviewMotion.measure(blank, blank, SIDE, SIDE) == null, "No confident match in blank scene");
        check(AlphaPreviewMotion.measure(source, blank, SIDE, SIDE) == null, "Scene cut");
        check(AlphaPreviewMotion.shutterAdvice(shift, 50, 1.0 / 125).contains("1/500"), "Moving preview warning");
        check(AlphaPreviewMotion.shutterAdvice(still, 50, 1.0 / 60).contains("1/100"), "Handheld warning");
        check(AlphaPreviewMotion.shutterAdvice(shift, 50, 1.0 / 500).isEmpty(), "Exposure at recommendation");
        check(AlphaPreviewMotion.shutterAdvice(null, Double.NaN, 1).isEmpty(), "Unknown focal length");
        check(AlphaPreviewMotion.shutterAdvice(shift, 50, 0).isEmpty(), "Unknown shutter time");
        int[] local = source.clone();
        int[] shifted = translate(source, 3, 0, 0);
        for (int y = 48; y < 80; y++) {
            System.arraycopy(shifted, y * SIDE + 48, local, y * SIDE + 48, 32);
        }
        AlphaPreviewMotion subject = AlphaPreviewMotion.measure(source, local, SIDE, SIDE);
        check(subject != null && subject.dx == 0 && subject.dy == 0 && subject.localMotion,
                "Center subject moves against a stationary background");
        check(AlphaPreviewMotion.shutterAdvice(subject, 50, 1.0 / 125).contains("Center moving"),
                "Local motion raises shutter advice");
        AlphaPreviewMotion pan = AlphaPreviewMotion.measure(source, shifted, SIDE, SIDE);
        check(pan != null && pan.moving() && !pan.localMotion, "Uniform pan does not imply local motion");
        AlphaSharpness history = new AlphaSharpness();
        check(history.update(52, false) == 52, "Initialize sharpness");
        check(history.update(54, true) == 54, "Warm up sharpness");
        check(history.update(90, true) == 54, "Reject transient sharpness spike");
        check(history.update(-1, true) == -1, "Missing detail clears sharpness history");
        check(history.update(22, true) == 22, "New sharpness after missing detail");
        check(history.update(30, false) == 30, "Discontinuity clears sharpness history");
        System.out.println("Sprint 11 sharpness, motion rejection and shutter advice passed");
    }
}
