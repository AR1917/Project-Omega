package com.github.ronyx2.omkamera;

import java.io.File;
import java.util.Random;

/** Synthetic blur/noise pairs drawn from fixed, real RAW sample tiles.
 * Compile and run unchanged against each revision. A tie is not a sharp win. */
public final class DetailReplay {
    private static int[] perturb(int[] input, int sigma, int seed, boolean blurred) {
        Random noise = new Random(seed);
        int[] output = new int[input.length];
        for (int tile = 0; tile < input.length; tile += 36) {
            for (int y = 0; y < 6; y++) {
                for (int x = 0; x < 6; x++) {
                    int i = tile + 6 * y + x;
                    double v = input[i];
                    if (blurred) {
                        v = 0;
                        for (int dy = -1; dy <= 1; dy++) {
                            for (int dx = -1; dx <= 1; dx++) {
                                int j = tile + 6 * Math.max(0, Math.min(5, y + dy))
                                        + Math.max(0, Math.min(5, x + dx));
                                v += (dy == 0 ? 2 : 1) * (dx == 0 ? 2 : 1) * input[j] / 16.0;
                            }
                        }
                    }
                    output[i] = Math.max(0, Math.min(1024, (int) Math.round(v + sigma * noise.nextGaussian())));
                }
            }
        }
        return output;
    }

    public static void main(String[] args) throws Exception {
        RawFile.useNative = false;
        int wins = 0, ties = 0, total = 0;
        for (String path : args) {
            RawFile file = new RawFile(new File(path));
            int[] samples;
            try {
                samples = AlphaRawStackQuality.sample(file);
            } finally {
                file.close();
            }
            for (int sigma : new int[]{0, 1, 2, 4, 6, 8, 10, 12}) {
                int localWins = 0, localTies = 0;
                for (int seed = 0; seed < 100; seed++) {
                    int[] sharp = perturb(samples, sigma, seed, false);
                    int[] soft = perturb(samples, 2 * sigma, seed + 200, true);
                    long a = AlphaRawStackQuality.detail(sharp);
                    long b = AlphaRawStackQuality.detail(soft);
                    if (a > b) localWins++;
                    if (a == b) localTies++;
                    total++;
                }
                System.out.println(file.file.getName() + " sigma=" + sigma + " sharp=" + localWins
                        + " ties=" + localTies + " blurred=" + (100 - localWins - localTies));
                wins += localWins;
                ties += localTies;
            }
        }
        System.out.println("total=" + total + " sharp=" + wins + " ties=" + ties + " blurred=" + (total - wins - ties));
    }
}
