package com.github.ronyx2.omkamera;

import java.util.Arrays;

/** One bounded linear-light gain across all four black-subtracted Bayer phases. */
final class AlphaExposureMatch {
    static final int ONE = 1 << 14;
    private static final int TILE = 36;
    private static final int MIN_SUPPORT = 6;

    private AlphaExposureMatch() {}

    // Compare detail at a common signal level when the frames establish a
    // reliable exposure relationship. Preserve each original sample for the
    // subsequent fit to the actual winning reference.
    static int reference(int[][] samples, int[][] phases, long[] scores, RawFile meta) {
        if (samples[0] == null) return 0;
        int[] brightness = new int[samples.length];
        for (int i = 0; i < samples.length; i++) {
            for (int value : samples[i]) brightness[i] += value;
        }
        int[] sorted = brightness.clone();
        Arrays.sort(sorted);
        int median = sorted[(sorted.length - 1) / 2];
        int anchor = 0;
        while (brightness[anchor] != median) anchor++;
        int[][] comparable = samples.clone();
        long[] ranking = scores.clone();
        for (int i = 0; i < samples.length; i++) {
            if (i == anchor || scores[i] == 0 || scores[anchor] == 0) continue;
            int gain = estimate(phases[anchor], phases[i], samples[i].length, meta.black, meta.white);
            if (gain == ONE) continue;
            comparable[i] = normalized(phases[i], samples[i].length, meta, gain);
            ranking[i] = AlphaRawStackQuality.detail(comparable[i]);
            // A difference under 1% on re-quantized samples is weak evidence.
            // Favor a source already at the central exposure when detail is tied.
            if (Math.abs(ranking[i] - scores[anchor]) * 100 <= scores[anchor]) {
                ranking[i] = Math.max(1, scores[anchor] - 1);
            }
        }
        return AlphaRawStackQuality.reference(comparable, ranking);
    }

    // Fit only modest, spatially coherent changes. A different hue, a black offset,
    // flat regions and changes isolated to a small patch do not establish exposure.
    static int estimate(int[] reference, int[] sample, int count, int[] black, int white) {
        if (count < 25 * TILE) return ONE;
        double[] gains = new double[count / TILE];
        double totalCross = 0, totalPower = 0;
        double low = Double.MAX_VALUE, high = 0;
        for (int p = 0; p < 4; p++) {
            int range = white - black[p];
            // Keep usable shadows in the spatial coverage test. The fit weights
            // brighter observations by their signal energy, suppressing near-black noise.
            int min = Math.max(64, range / 128), max = range * 15 / 16;
            int used = 0;
            for (int start = 0; start < count; start += TILE) {
                int a = 0, b = 0, n = 0;
                for (int i = start; i < start + TILE; i++) {
                    int r = reference[4 * i + p] - black[p], c = sample[4 * i + p] - black[p];
                    if (r < min || c < min || r > max || c > max) continue;
                    a += r;
                    b += c;
                    n++;
                }
                if (n >= TILE / 3) gains[used++] = (double) a / b;
            }
            if (used < MIN_SUPPORT) return ONE;
            Arrays.sort(gains, 0, used);
            double median = gains[used / 2];
            if (median < .91 || median > 1.09 || Math.abs(median - 1) < .006) return ONE;
            double cross = 0, power = 0, sumR = 0, sumC = 0;
            int points = 0, good = 0, quadrants = 0;
            for (int tile = 0; tile < count / TILE; tile++) {
                int n = 0, a = 0, b = 0;
                double xy = 0, xx = 0, residualPower = 0;
                for (int i = tile * TILE; i < (tile + 1) * TILE; i++) {
                    int r = reference[4 * i + p] - black[p], c = sample[4 * i + p] - black[p];
                    if (r < min || c < min || r > max || c > max) continue;
                    n++;
                    a += r;
                    b += c;
                    double residual = r - median * c;
                    residualPower += residual * residual;
                    xy += (double) c * r;
                    xx += (double) c * c;
                }
                if (n < TILE / 3) continue;
                double residualSum = a - median * b;
                double scatter = Math.max(0, residualPower - residualSum * residualSum / n);
                double allowance = Math.min(5.0 * n, 2.5 * Math.sqrt(scatter));
                if (Math.abs(residualSum) > .01 * b + 2 * n + allowance) continue;
                if (tile < 25) quadrants |= 1 << ((tile / 5 < 2 ? 0 : 2) + (tile % 5 < 2 ? 0 : 1));
                good++;
                cross += xy;
                power += xx;
                sumR += a;
                sumC += b;
                points += n;
            }
            if (good < MIN_SUPPORT || good * 4 < used * 3 || Integer.bitCount(quadrants) < 3) return ONE;
            double gain = cross / power;
            // Require signal spread and check a free-intercept fit for additive bias.
            double variance = power - sumC * sumC / points;
            if (variance < .025 * power) return ONE;
            double slope = (cross - sumC * sumR / points) / variance;
            double intercept = (sumR - slope * sumC) / points;
            if (Math.abs(intercept) > 2 + .22 * Math.abs(sumR - sumC) / points) return ONE;
            low = Math.min(low, gain);
            high = Math.max(high, gain);
            totalCross += cross;
            totalPower += power;
        }
        double gain = totalCross / totalPower;
        if (high - low > .004 || gain < .92 || gain > 1.08 || Math.abs(gain - 1) < .008) return ONE;
        return (int) Math.round(gain * ONE);
    }

    static int apply(int value, int black, int gain) {
        // Even at the upper bound, a 16-bit sample times the Q14 gain fits in a signed int.
        return Math.max(0, black + (((value - black) * gain + ONE / 2) >> 14));
    }

    static int[] normalized(int[] phases, int count, RawFile meta, int gain) {
        int[] green = new int[count];
        for (int i = 0; i < count; i++) {
            int sum = 0;
            for (int p = 0; p < 4; p++) {
                if (meta.cfa[p] != 1) continue;
                int b = meta.black[p];
                int v = apply(phases[4 * i + p], b, gain) - b;
                sum += Math.max(0, Math.min(1024, v * 1024 / (meta.white - b)));
            }
            green[i] = sum / 2;
        }
        return green;
    }
}
