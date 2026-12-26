package com.github.ronyx2.omkamera;

import java.util.Arrays;

public final class AlphaSprint18Test {
    public static void main(String[] args) {
        int[] dx = new int[25], dy = new int[25], best = new int[25], next = new int[25];
        Arrays.fill(next, 300);
        Arrays.fill(dx, 2);
        if (AlphaRawStackQuality.geometry(100, 100, dx, dy, best, next) != null) {
            throw new AssertionError("Translation must not be flagged as rotation or scale");
        }
        for (int i = 0; i < 25; i++) {
            dx[i] = -2 * (i / 5 - 2);
            dy[i] = 2 * (i % 5 - 2);
        }
        if (!"possible rotation".equals(AlphaRawStackQuality.geometry(100, 100, dx, dy, best, next))) {
            throw new AssertionError("Rotation pattern");
        }
        for (int i = 0; i < 25; i++) {
            dx[i] = 2 * (i % 5 - 2);
            dy[i] = 2 * (i / 5 - 2);
        }
        if (!"possible scale change".equals(AlphaRawStackQuality.geometry(100, 100, dx, dy, best, next))) {
            throw new AssertionError("Scale pattern");
        }
        Arrays.fill(next, 0);
        if (AlphaRawStackQuality.geometry(100, 100, dx, dy, best, next) != null) {
            throw new AssertionError("Ambiguous patches must not trigger a diagnostic");
        }

        byte[] map = new byte[25];
        int[] reference = new int[25 * 36];
        int[] moved = reference.clone();
        Arrays.fill(moved, 12 * 36, 13 * 36, 80);
        AlphaRawStackQuality.markPreview(map, reference, moved);
        AlphaRawStackQuality.markPreview(map, reference, reference);
        for (int i = 0; i < map.length; i++) {
            if (map[i] != (i == 12 ? 2 : 1)) throw new AssertionError("Expected stable preview warning");
        }
        System.out.println("Sprint 18 rotation and scale evidence, ambiguous patches and merge grid passed");
    }
}
