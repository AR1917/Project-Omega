package com.github.ronyx2.omkamera;

public final class AlphaRcEndToEndTiffTest {
    public static void main(String[] args) throws Exception {
        int w = 16, h = 16;
        int[] f0 = new int[w * h];
        int[] f1 = new int[w * h];
        for (int i = 0; i < w * h; i++) {
            f0[i] = 2000;
            f1[i] = 2040;
        }
        f1[20] = 6000; // motion outlier -> rejected

        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        int[] fused = RawTools.combineAdaptiveRc(new int[][]{f0, f1}, w, h, 512, 16383, 50.0, mgr);
        if (fused[20] != 2000 || Math.abs(fused[0] - 2017) > 2) {
            throw new AssertionError("Expected motion-rejected 2000 and fused ~2016, got " + fused[20] + " / " + fused[0]);
        }
        if (mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("Expected workspace released to 0");
        }
        System.out.println("AlphaRcEndToEndTiffTest passed");
    }
}
