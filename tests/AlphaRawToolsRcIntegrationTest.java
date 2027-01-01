package com.github.ronyx2.omkamera;

public final class AlphaRawToolsRcIntegrationTest {
    public static void main(String[] args) {
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        int[] f0 = new int[]{2000, 2000, 2000, 16383};
        int[] f1 = new int[]{2020, 5000, 2020, 15000};
        int[] out = RawTools.combineAdaptiveRc(new int[][]{f0, f1}, 2, 2, 512, 16383, 40.0, mgr);
        if (out[1] != 2000 || out[3] != 16383) {
            throw new AssertionError("RawTools.combineAdaptiveRc failed motion/saturation check");
        }
        int[] cfa = new int[36];
        for (int i = 0; i < 36; i++) cfa[i] = 1000;
        int s = RawTools.sampleCfaSafe(cfa, 6, 6, 2, 2, new double[]{1.0, 0.0, 0.0, 0.0, 1.0, 0.0});
        if (s != 1000) {
            throw new AssertionError("RawTools.sampleCfaSafe failed");
        }
        System.out.println("AlphaRawToolsRcIntegrationTest passed");
    }
}
