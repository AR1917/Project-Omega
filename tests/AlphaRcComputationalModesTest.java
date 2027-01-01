package com.github.ronyx2.omkamera;

public final class AlphaRcComputationalModesTest {
    public static void main(String[] args) {
        // 1. CFA-safe same-phase fractional resampling
        int w = 8, h = 8;
        int[] cfa = new int[w * h];
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                // Distinct values per Bayer phase: R=1000, G=2000, B=3000
                int phase = ((y & 1) << 1) | (x & 1);
                cfa[y * w + x] = (phase == 0) ? 1000 : (phase == 3 ? 3000 : 2000);
            }
        }
        // Fractional sample on R sublattice (phaseY=0, phaseX=0) must stay 1000, never mix G/B
        int rSample = AlphaRcComputationalModes.sampleCfaSamePhase(cfa, w, h, 2.5, 2.5, 0, 0);
        if (rSample != 1000) {
            throw new AssertionError("Expected CFA-safe R sample 1000, got " + rSample);
        }
        // Out-of-bounds must return -1 (never clamp into wrong phase)
        if (AlphaRcComputationalModes.sampleCfaSamePhase(cfa, w, h, -1.0, 2.0, 0, 0) != -1) {
            throw new AssertionError("Expected -1 for out-of-bounds sample");
        }

        // 2. 54 MP / 96 MP workspace admission
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        if (!AlphaRcComputationalModes.canRunSuperResolution(9000, 6000, 256, 256, mgr)) {
            throw new AssertionError("Expected 54 MP tiled SR to fit 16 MiB workspace");
        }
        if (!AlphaRcComputationalModes.canRunSuperResolution(12000, 8000, 256, 256, mgr)) {
            throw new AssertionError("Expected 96 MP tiled SR to fit 16 MiB workspace");
        }

        // 3. Directional deblurring preserves saturation
        int[] tile = new int[]{1000, 1000, 1000, 1000, 16383, 1000, 1000, 1000, 1000};
        AlphaRcComputationalModes.deblurTileInPlace(tile, 3, 3, 0.2, 16383);
        if (tile[4] != 16383) {
            throw new AssertionError("Expected saturated center preserved");
        }
        System.out.println("AlphaRcComputationalModesTest passed");
    }
}
