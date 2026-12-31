package com.github.ronyx2.omkamera;

public final class AlphaRcEndToEndTest {
    public static void main(String[] args) {
        int w = 24, h = 24;
        int[] ref = new int[w * h];
        int[] shifted = new int[w * h];
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                ref[y * w + x] = 1000 + (x * 50) + (y * 30);
            }
        }
        // Shift src by (+2, +2) relative to ref
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                int sy = Math.max(0, Math.min(h - 1, y - 2));
                int sx = Math.max(0, Math.min(w - 1, x - 2));
                shifted[y * w + x] = ref[sy * w + sx];
            }
        }

        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        int[] out = AlphaRcTiledStacker.alignAndStackBayerTiled(
                new int[][]{ref, shifted}, w, h, 8, 8, 512, 16383, 100, 4, mgr);

        // Interior pixel (10, 10) should match ref[10, 10] after alignment
        int idx = 10 * w + 10;
        if (Math.abs(out[idx] - ref[idx]) > 5) {
            throw new AssertionError("Expected aligned interior pixel near " + ref[idx] + ", got " + out[idx]);
        }
        System.out.println("AlphaRcEndToEndTest passed");
    }
}
