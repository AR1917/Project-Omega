package com.github.ronyx2.omkamera;

/** Relative edge strength on independent 6 x 6 green tiles, normalized to 0..1024. */
final class AlphaRawDetail {
    private static final int SIDE = 6, TILE = SIDE * SIDE;
    private static final int STRONG = 112;

    private AlphaRawDetail() {}

    static long score(int[] values) {
        if (values == null || values.length == 0 || values.length % TILE != 0) return 0;
        long energy = 0, squares = 0, texture = 0;
        int strongPairs = 0;
        for (int tile = 0; tile < values.length; tile += TILE) {
            for (int axis = 0; axis < 2; axis++) {
                int across = axis == 0 ? 1 : SIDE;
                int along = axis == 0 ? SIDE : 1;
                for (int line = 0; line < SIDE - 1; line++) {
                    for (int x = 0; x < SIDE - 1; x++) {
                        int i = tile + line * along + x * across;
                        int g = values[i + across] - values[i];
                        if (Math.abs(g) < 2) continue;

                        // Compare disjoint gradients on adjacent lines. A one-sample
                        // offset admits diagonal edges. Opposite signs cancel the
                        // average response to independent, symmetric sensor noise.
                        for (int dx = -1; dx <= 1; dx++) {
                            if (x + dx < 0 || x + dx >= SIDE - 1) continue;
                            int j = i + along + dx * across;
                            int h = values[j + across] - values[j];
                            int weak = Math.min(Math.abs(g), Math.abs(h));
                            if (weak < 2) continue;
                            // Limit either gradient to twice its partner to bound
                            // the influence of an isolated hot or dead photosite.
                            int product = g * h;
                            long magnitude = Math.min(Math.abs(product), 2 * weak * weak);
                            if (dx == 0) magnitude *= 3;
                            energy += product > 0 ? magnitude : -magnitude;
                            squares += magnitude * magnitude;
                            if (weak >= STRONG && product > 0) {
                                texture += magnitude;
                                strongPairs++;
                            }
                        }
                    }
                }
            }
        }
        // The confidence gate is heuristic because nearby pairs overlap. Strong
        // repeated edges also preserve fine textures with alternating polarity.
        long coherent = energy > 3 * Math.sqrt(squares) ? energy : 0;
        long accepted = Math.max(coherent, strongPairs >= 4 ? texture : 0);
        return Math.round(Math.sqrt(accepted));
    }
}
