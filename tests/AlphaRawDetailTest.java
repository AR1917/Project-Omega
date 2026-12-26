package com.github.ronyx2.omkamera;

import java.util.Arrays;
import java.util.Random;

public final class AlphaRawDetailTest {
    private static final int TILES = 41;
    private static final int TRIALS = 100;

    private static int edge(int tile, int x, int y) {
        int position;
        switch (tile % 5) {
            case 0: position = x; break;
            case 1: position = y; break;
            case 2: position = x + y - 2; break;
            case 3: position = ((x + 2) / 2 + (y + 2) / 2) % 2 * 5; break;
            default: position = x + (y + tile % 2 + 2) / 2 - 2;
        }
        return position >= 2 + tile % 3 ? 1 : 0;
    }

    // Independent synthetic tiles on the same 0..1024 scale as the green sampler.
    // Blur uses the separable [1 2 1] / 4 kernel before adding independent noise.
    private static int[] scene(int seed, int contrast, int sigma, boolean blur) {
        int[] values = new int[TILES * 36];
        Random noise = new Random(seed);
        for (int t = 0; t < TILES; t++) {
            for (int y = 0; y < 6; y++) {
                for (int x = 0; x < 6; x++) {
                    int level = 16 * edge(t, x, y);
                    if (blur) {
                        level = 0;
                        for (int dy = -1; dy <= 1; dy++) {
                            for (int dx = -1; dx <= 1; dx++) {
                                level += (dx == 0 ? 2 : 1) * (dy == 0 ? 2 : 1) * edge(t, x + dx, y + dy);
                            }
                        }
                    }
                    values[t * 36 + y * 6 + x] = (int) Math.round(
                            350 + contrast * level / 16.0 + sigma * noise.nextGaussian());
                }
            }
        }
        return values;
    }

    // Frozen Sprint 21 scorer, used only as a comparison on the same inputs.
    private static long baseline(int[] values) {
        long sum = 0;
        for (int t = 0; t < values.length; t += 36) {
            for (int y = 0; y < 5; y++) {
                for (int x = 0; x < 5; x++) {
                    int i = t + 6 * y + x;
                    int a = values[i], b = values[i + 1], c = values[i + 6], d = values[i + 7];
                    sum += Math.max(0, Math.abs(a + c - b - d) - 16)
                            + Math.max(0, Math.abs(a + b - c - d) - 16);
                }
            }
        }
        return sum;
    }

    public static void main(String[] args) {
        if (AlphaRawDetail.score(null) != 0 || AlphaRawDetail.score(new int[35]) != 0) {
            throw new AssertionError("Invalid tile buffers must have no evidence");
        }
        int[] isolated = new int[36 * TILES];
        for (int t = 0; t < TILES; t++) {
            Arrays.fill(isolated, 36 * t, 36 * (t + 1), t * 20);
            isolated[36 * t + t % 36] = t % 2 == 0 ? 1024 : 0;
        }
        if (AlphaRawStackQuality.detail(isolated) != 0 || baseline(isolated) == 0) {
            throw new AssertionError("Hot pixels, dead pixels or tile seams counted as sharp edges");
        }
        int[] crisp = scene(0, 8, 0, false), smooth = scene(0, 8, 0, true);
        long sharp = AlphaRawStackQuality.detail(crisp), soft = AlphaRawStackQuality.detail(smooth);
        if (sharp <= soft || soft <= 0 || soft * 4 >= sharp * 3
                || AlphaRawStackQuality.reference(new int[][]{smooth, crisp}, new long[]{soft, sharp}) != 1
                || AlphaRawStackQuality.reference(new int[][]{crisp, smooth}, new long[]{sharp, soft}) != 0) {
            throw new AssertionError("Voting must not prefer blur on mutually agreeing low-contrast tiles");
        }
        int oldWins = 0, wins = 0, equalNoiseWins = 0, falseDetail = 0, oldFalseDetail = 0;
        for (int trial = 0; trial < TRIALS; trial++) {
            int[] focused = scene(trial, 32, 6, false);
            int[] blurred = scene(200 + trial, 32, 12, true);
            int[] flat = scene(400 + trial, 0, 12, false);
            if (baseline(focused) > baseline(blurred)) oldWins++;
            long score = AlphaRawStackQuality.detail(focused);
            if (score > AlphaRawStackQuality.detail(blurred)) wins++;
            if (score > AlphaRawStackQuality.detail(scene(600 + trial, 32, 6, true))) equalNoiseWins++;
            if (AlphaRawStackQuality.detail(flat) != 0) falseDetail++;
            if (baseline(flat) != 0) oldFalseDetail++;
        }
        System.out.println("RAW detail, " + TRIALS + " synthetic trials per case: sharp wins with noisier blur "
                + oldWins + " -> " + wins + ", sharp wins at equal noise " + equalNoiseWins
                + ", flat noise scored as detail " + oldFalseDetail + " -> " + falseDetail);
        if (wins < 95 || wins <= oldWins || equalNoiseWins < 95 || falseDetail > 2) {
            throw new AssertionError("Noise-resistant RAW detail regression");
        }
    }
}
