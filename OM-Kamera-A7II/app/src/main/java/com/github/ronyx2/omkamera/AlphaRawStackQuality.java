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
        return sample(raw, 0, 0);
    }

    private static int[] sample(RawFile raw, int offsetX, int offsetY) throws IOException {
        if (raw.cropW < GRID * BAND || raw.cropH < GRID * BAND) return null;
        int[] band = new int[raw.width * BAND];
        boolean offset = raw.cropW >= 96 && raw.cropH >= 96;
        int tiles = GRID * GRID + (offset ? (GRID - 1) * (GRID - 1) : 0);
        int[] values = new int[tiles * TILE];
        int index = 0;
        for (int pass = 0; pass < (offset ? 2 : 1); pass++) {
            int count = GRID - pass;
            for (int row = 0; row < count; row++) {
                int y0 = raw.cropY + (raw.cropH * (2 * row + 1 + pass) / (2 * GRID) - SIDE);
                y0 += offsetY;
                if (y0 < 0 || y0 + BAND > raw.height) return null;
                raw.readBand(y0, BAND, band);
                for (int col = 0; col < count; col++) {
                    int x0 = raw.cropX + (raw.cropW * (2 * col + 1 + pass) / (2 * GRID) - SIDE);
                    x0 += offsetX;
                    if (x0 < 0 || x0 + BAND > raw.width) return null;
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
        }
        return values;
    }

    // Even sensor offsets preserve the phase of every Bayer sample.
    static int[] shift(RawFile raw, int[] reference, long detail, int[] baseline) throws IOException {
        if (reference == null || baseline == null || detail == 0) return null;
        int best = error(reference, baseline);
        int next = Integer.MAX_VALUE;
        int[] shift = null;
        for (int dy = -4; dy <= 4; dy += 2) {
            for (int dx = -4; dx <= 4; dx += 2) {
                if (dx == 0 && dy == 0) continue;
                int[] candidate = sample(raw, dx, dy);
                if (candidate == null) continue;
                int error = error(reference, candidate);
                if (error < best) {
                    next = best;
                    best = error;
                    shift = rejection(reference, candidate, detail, detail(candidate)) == null
                            ? new int[]{dx, dy} : null;
                } else {
                    next = Math.min(next, error);
                }
            }
        }
        return shift != null && next - best >= 2 * reference.length
                && best * 5L <= next * 4L ? shift : null;
    }

    private static int error(int[] reference, int[] candidate) {
        int sum = 0;
        for (int i = 0; i < reference.length; i++) sum += Math.abs(reference[i] - candidate[i]);
        return sum;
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

    static int reference(int[][] samples, long[] detail) {
        int best = 0;
        int support = -1;
        for (int i = 0; i < samples.length; i++) {
            int votes = 1;
            for (int j = 0; j < samples.length; j++) {
                if (i != j && rejection(samples[i], samples[j], detail[i], detail[j]) == null) votes++;
            }
            if (votes > support || (votes == support && detail[i] > detail[best])) {
                best = i;
                support = votes;
            }
        }
        return best;
    }

    private static int badTiles(int[] reference, int[] candidate) {
        int bad = 0;
        for (int tile = 0; tile < reference.length; tile += TILE) {
            int difference = 0;
            int outliers = 0;
            for (int i = tile; i < tile + TILE; i++) {
                int delta = Math.abs(reference[i] - candidate[i]);
                difference += delta;
                if (delta > 48) outliers++;
            }
            if (difference > 16 * TILE || outliers > 2) bad++;
        }
        return bad;
    }

    private static boolean brightnessChange(int[] reference, int[] candidate) {
        int brighter = 0, darker = 0, usable = 0;
        for (int tile = 0; tile < reference.length; tile += TILE) {
            int sum = 0, count = 0;
            for (int i = tile; i < tile + TILE; i++) {
                if (reference[i] < 16 || reference[i] > 1000 || candidate[i] > 1000) continue;
                sum += candidate[i] - reference[i];
                count++;
            }
            if (count < TILE / 2) continue;
            usable++;
            if (sum > 12 * count) brighter++;
            if (sum < -12 * count) darker++;
        }
        return usable >= 5 && Math.max(brighter, darker) * 5 >= usable * 4;
    }

    static boolean localDisagreement(int[] reference, int[] candidate) {
        return badTiles(reference, candidate) * 5 <= reference.length / TILE;
    }

    static String rejection(int[] reference, int[] candidate, long referenceDetail, long candidateDetail) {
        if (reference == null || candidate == null || referenceDetail == 0) return "insufficient detail";
        if (brightnessChange(reference, candidate)) return "widespread brightness change";
        if (candidateDetail * 4 < referenceDetail * 3) return "detail loss";
        return badTiles(reference, candidate) == 0 ? null : "sampled region disagreement";
    }
}
