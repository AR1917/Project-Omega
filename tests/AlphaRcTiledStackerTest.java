package com.github.ronyx2.omkamera;

public final class AlphaRcTiledStackerTest {
    public static void main(String[] args) {
        int w = 16, h = 16;
        int[] ref = new int[w * h];
        int[] f1 = new int[w * h];
        for (int i = 0; i < w * h; i++) {
            ref[i] = 2000;
            f1[i] = 2020;
        }
        // Moving pixel rejected -> stays at ref (2000)
        f1[5] = 4500;
        // Saturated pixel preserved -> stays at 16383
        ref[10] = 16383;
        f1[10] = 15000;

        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        int[] out = AlphaRcTiledStacker.stackBayerTiled(
                new int[][]{ref, f1}, w, h, 8, 8, 512, 16383, 100, mgr);

        if (out[0] != 2010) {
            throw new AssertionError("Expected static pixel average 2010, got " + out[0]);
        }
        if (out[5] != 2000) {
            throw new AssertionError("Expected motion-rejected pixel 2000, got " + out[5]);
        }
        if (out[10] != 16383) {
            throw new AssertionError("Expected saturated pixel 16383 preserved, got " + out[10]);
        }
        if (mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("Expected workspace bytes released to 0");
        }
        System.out.println("AlphaRcTiledStackerTest passed");
    }
}
