package com.github.ronyx2.omkamera;

import java.io.IOException;

/** Sparse, same-CFA checks for a fixed-exposure noise-reduction burst. */
final class AlphaRawStackQuality {
    private static final int GRID = 5;
    private static final int SIDE = 6;
    private static final int BAND = 2 * SIDE;
    private static final int TILE = SIDE * SIDE;

    private AlphaRawStackQuality() {}

    static int[] sample(RawFile raw) throws IOException {
        if (raw.cropW < GRID * BAND || raw.cropH < GRID * BAND) return null;
        int[] band = new int[raw.width * BAND];
        int[] values = new int[GRID * GRID * TILE];
        int index = 0;
        for (int row = 0; row < GRID; row++) {
            int y0 = raw.cropY + (raw.cropH * (2 * row + 1) / (2 * GRID) - SIDE);
            raw.readBand(y0, BAND, band);
            for (int col = 0; col < GRID; col++) {
                int x0 = raw.cropX + (raw.cropW * (2 * col + 1) / (2 * GRID) - SIDE);
                for (int y = 0; y < BAND; y += 2) {
                    for (int x = x0; x < x0 + BAND; x += 2) {
                        int sum = 0;
                        for (int dy = 0; dy < 2; dy++) {
                            for (int dx = 0; dx < 2; dx++) {
                                int phase = ((y0 + y + dy) & 1) * 2 + ((x + dx) & 1);
                                if (raw.cfa[phase] == 1) {
                                    int level = band[(y + dy) * raw.width + x + dx] - raw.black[phase];
                                    sum += Math.max(0, Math.min(1024, level * 1024 / (raw.white - raw.black[phase])));
                                }
                            }
                        }
                        values[index++] = sum / 2;
                    }
                }
            }
        }
        return values;
    }

    static long detail(int[] values) {
        if (values == null) return 0;
        long score = 0;
        for (int tile = 0; tile < values.length; tile += TILE) {
            for (int y = 0; y < SIDE - 1; y++) {
                for (int x = 0; x < SIDE - 1; x++) {
                    int i = tile + y * SIDE + x;
                    int horizontal = values[i] + values[i + SIDE] - values[i + 1] - values[i + SIDE + 1];
                    int vertical = values[i] + values[i + 1] - values[i + SIDE] - values[i + SIDE + 1];
                    score += Math.max(0, Math.abs(horizontal) - 16) + Math.max(0, Math.abs(vertical) - 16);
                }
            }
        }
        return score;
    }

    static boolean compatible(int[] reference, int[] candidate, long referenceDetail, long candidateDetail) {
        if (reference == null || candidate == null || referenceDetail == 0
                || candidateDetail * 4 < referenceDetail * 3) return false;
        for (int tile = 0; tile < reference.length; tile += TILE) {
            int differences = 0;
            int outliers = 0;
            for (int i = tile; i < tile + TILE; i++) {
                int delta = Math.abs(reference[i] - candidate[i]);
                differences += delta;
                if (delta > 48) outliers++;
            }
            if (differences > 16 * TILE || outliers > 2) return false;
        }
        return true;
    }
}
