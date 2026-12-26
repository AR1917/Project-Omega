package com.github.ronyx2.omkamera;

import java.io.IOException;

/** Sparse, same-CFA checks for a fixed-exposure noise-reduction burst. */
final class AlphaRawStackQuality {
    static final int GRID = 5;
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

    static final class Alignment {
        final int[] shift;
        final String geometry;

        Alignment(int[] shift, String geometry) {
            this.shift = shift;
            this.geometry = geometry;
        }
    }

    // Even sensor offsets preserve every Bayer phase.
    static Alignment alignment(RawFile raw, int[] reference, long detail, int[] baseline) throws IOException {
        if (reference == null || baseline == null || detail == 0) return new Alignment(null, null);
        int tiles = reference.length / TILE;
        int[] bestTiles = new int[tiles], nextTiles = new int[tiles];
        int[] x = new int[tiles], y = new int[tiles];
        java.util.Arrays.fill(bestTiles, Integer.MAX_VALUE);
        java.util.Arrays.fill(nextTiles, Integer.MAX_VALUE);
        int best = Integer.MAX_VALUE, next = Integer.MAX_VALUE;
        int[] shift = null;
        for (int dy = -4; dy <= 4; dy += 2) {
            for (int dx = -4; dx <= 4; dx += 2) {
                int[] candidate = dx == 0 && dy == 0 ? baseline : sample(raw, dx, dy);
                if (candidate == null) continue;
                int total = 0;
                for (int tile = 0; tile < tiles; tile++) {
                    int error = tileError(reference, candidate, tile);
                    total += error;
                    if (error < bestTiles[tile]) {
                        nextTiles[tile] = bestTiles[tile];
                        bestTiles[tile] = error;
                        x[tile] = dx;
                        y[tile] = dy;
                    } else {
                        nextTiles[tile] = Math.min(nextTiles[tile], error);
                    }
                }
                if (total < best) {
                    next = best;
                    best = total;
                    shift = (dx != 0 || dy != 0)
                            && rejection(reference, candidate, detail, detail(candidate)) == null
                            ? new int[]{dx, dy} : null;
                } else {
                    next = Math.min(next, total);
                }
            }
        }
        if (shift != null && next - best >= 2 * reference.length && best * 5L <= next * 4L) {
            return new Alignment(shift, null);
        }
        return new Alignment(null, geometry(raw.cropW, raw.cropH, x, y, bestTiles, nextTiles));
    }

    // Fit a first-order rotation and uniform-scale field around the sampled optical center.
    static String geometry(int width, int height, int[] dx, int[] dy, int[] best, int[] next) {
        double sx = 0, sy = 0, su = 0, sv = 0, ss = 0, scale = 0, rotation = 0, energy = 0;
        int count = 0;
        // Fit only the primary grid so small/cropped frames use the same coordinate convention.
        for (int i = 0; i < GRID * GRID; i++) {
            if (best[i] > 12 * TILE || next[i] - best[i] < 3 * TILE) continue;
            double x = (i % GRID - 2) * width / (double) GRID;
            double y = (i / GRID - 2) * height / (double) GRID;
            double u = dx[i], v = dy[i];
            sx += x;
            sy += y;
            su += u;
            sv += v;
            ss += x * x + y * y;
            scale += x * u + y * v;
            rotation += x * v - y * u;
            energy += u * u + v * v;
            count++;
        }
        if (count < 8) return null;
        ss -= (sx * sx + sy * sy) / count;
        if (ss < ((double) width * width + (double) height * height) / 3) return null;
        energy -= (su * su + sv * sv) / count;
        scale -= (sx * su + sy * sv) / count;
        rotation -= (sx * sv - sy * su) / count;
        double explained = (scale * scale + rotation * rotation) / ss;
        // Quantized offsets need both a clear trend and low residual error.
        if (explained < 1.5 * count || explained < 0.75 * energy || energy - explained > count) return null;
        boolean scales = scale * scale / ss >= count;
        boolean rotates = rotation * rotation / ss >= count;
        if (scales && rotates) return "possible rotation and scale change";
        if (scales) return "possible scale change";
        if (rotates) return "possible rotation";
        return null;
    }

    private static int tileError(int[] reference, int[] candidate, int tile) {
        int sum = 0;
        for (int i = tile * TILE; i < (tile + 1) * TILE; i++) sum += Math.abs(reference[i] - candidate[i]);
        return sum;
    }

    /** Primary-grid estimate. Flag any tile that needs local screening. */
    static void markPreview(byte[] map, int[] reference, int[] candidate) {
        if (reference == null || candidate == null) {
            java.util.Arrays.fill(map, (byte) 2);
            return;
        }
        for (int tile = 0; tile < map.length; tile++) {
            if (map[tile] == 0) map[tile] = 1;
            if (tileError(reference, candidate, tile) > 16 * TILE || outliers(reference, candidate, tile) > 2) {
                map[tile] = 2;
            }
        }
    }

    private static int outliers(int[] reference, int[] candidate, int tile) {
        int count = 0;
        for (int i = tile * TILE; i < (tile + 1) * TILE; i++) {
            if (Math.abs(reference[i] - candidate[i]) > 48) count++;
        }
        return count;
    }

    static int[] shiftedSample(RawFile raw, int[] shift) throws IOException {
        return sample(raw, shift[0], shift[1]);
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
