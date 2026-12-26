package com.github.ronyx2.omkamera;

import java.util.Arrays;

/** Sparse per-16x2-cell consensus on an isolated, transient discrepancy.
 * Persistent defects in all inputs are outside the scope of temporal screening. */
final class AlphaImpulseGuard {
    private final int[] index, sum, low, high;
    private final byte[] votes;
    private final int[] skipped, repaired;
    private final int threshold, width;

    AlphaImpulseGuard(int width, int columns, int rows, int threshold) {
        this.width = width;
        this.threshold = threshold;
        int slots = columns * ((rows + 1) / 2);
        index = new int[slots];
        sum = new int[slots];
        low = new int[slots];
        high = new int[slots];
        votes = new byte[slots];
        skipped = new int[rows];
        repaired = new int[rows];
    }

    void reset() {
        Arrays.fill(votes, (byte) 0);
        Arrays.fill(skipped, 0);
        Arrays.fill(repaired, 0);
    }

    // The entire surrounding 5x5 window must agree across frames. No interpolation,
    // resampling across Bayer phases, or decisions at incomplete overlap margins.
    boolean isolated(int[] reference, int[] candidate, int dx, int x, int y,
                     int left, int right, int rows) {
        if (x < left + 2 || x >= right - 2 || y < 2 || y >= rows - 2) return false;
        int center = y * width + x;
        for (int row = y - 2; row <= y + 2; row++) {
            int i = row * width + x - 2;
            for (int end = i + 5; i < end; i++) {
                if (i != center && (candidate[i + dx] < 0
                        || Math.abs(reference[i] - candidate[i + dx]) > threshold / 4)) return false;
            }
        }
        return true;
    }

    // Only a strong spatial extreme in the reference itself can be replaced.
    void exclude(int row, int col, int slot, int[] reference, int refIndex, int value) {
        skipped[row]++;
        if (Math.abs(reference[refIndex] - value) <= 2 * threshold) return;
        int min = 65535, max = 0;
        for (int dy = -2; dy <= 2; dy += 2) {
            for (int dx = -2; dx <= 2; dx += 2) {
                if (dx == 0 && dy == 0) continue;
                int level = reference[refIndex + dy * width + dx];
                min = Math.min(min, level);
                max = Math.max(max, level);
            }
        }
        int original = reference[refIndex];
        if (original >= min - threshold && original <= max + threshold) return;
        if (value < min - threshold || value > max + threshold) return;
        int pixel = row * width + col;
        if (votes[slot] == 0) {
            index[slot] = pixel;
            sum[slot] = low[slot] = high[slot] = value;
        } else {
            if (pixel != index[slot]) return;
            sum[slot] += value;
            low[slot] = Math.min(low[slot], value);
            high[slot] = Math.max(high[slot], value);
        }
        votes[slot]++;
    }

    void finish(int others, int[] acc, byte[] counts, byte[] weights) {
        if (others < 2) return;
        for (int slot = 0; slot < votes.length; slot++) {
            if (votes[slot] != others || high[slot] - low[slot] > threshold / 4) continue;
            int pixel = index[slot];
            if (counts[pixel] != 1) continue;
            acc[pixel] = AlphaMergeWeights.FULL * sum[slot];
            weights[pixel] = (byte) (AlphaMergeWeights.FULL * others);
            counts[pixel] = (byte) others;
            repaired[pixel / width]++;
        }
    }

    int repairs(int row) { return repaired[row]; }
    int exclusions(int row, int others) { return skipped[row] - repaired[row] * others; }
}
