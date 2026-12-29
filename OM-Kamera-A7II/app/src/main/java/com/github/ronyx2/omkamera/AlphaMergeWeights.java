package com.github.ronyx2.omkamera;

/** Integer weights in units of one quarter of a full frame contribution. */
final class AlphaMergeWeights {
    static final int FULL = 4;
    // The outermost pair in the feather ramp also needs a complete 5x5 impulse check.
    static final int HALO_ROWS = 2 * (FULL - 1) + 2;

    private AlphaMergeWeights() {}

    static int vertical(boolean[] rejected, int cell, int columns, int group, int groups) {
        if (rejected == null || columns <= 0 || groups <= 0 || cell < 0 || cell >= rejected.length
                || group < 0 || group >= groups) {
            throw new IllegalArgumentException("Invalid merge grid parameters");
        }
        for (int distance = 1; distance < FULL; distance++) {
            if ((group >= distance && rejected[cell - distance * columns])
                    || (group + distance < groups && rejected[cell + distance * columns])) {
                return distance;
            }
        }
        return FULL;
    }

    static int pair(int vertical, boolean west, boolean east, int x, int left, int right) {
        int weight = vertical;
        if (west) weight = Math.min(weight, 1 + (x - left) / 2);
        if (east) weight = Math.min(weight, 1 + (right - 1 - x) / 2);
        return weight;
    }
}
