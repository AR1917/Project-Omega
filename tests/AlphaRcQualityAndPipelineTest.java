package com.github.ronyx2.omkamera;

public final class AlphaRcQualityAndPipelineTest {
    public static void main(String[] args) {
        // 1. Automatic fractional shift estimation (no manually supplied transform)
        final int w = 64, h = 64;
        AlphaRcTiledStacker.TileReader reader = new AlphaRcTiledStacker.TileReader() {
            @Override
            public void readTile(int frameIdx, int x0, int y0, int tw, int th, int[] dst) {
                int shift = (frameIdx == 1) ? 2 : 0;
                for (int y = 0; y < th; y++) {
                    int gy = y0 + y - shift;
                    for (int x = 0; x < tw; x++) {
                        int gx = x0 + x - shift;
                        dst[y * tw + x] = 1500 + ((gx & 15) * 60) + ((gy & 15) * 40);
                    }
                }
            }
        };
        double[] est = AlphaRcComputationalModes.estimateFractionalShift(reader, w, h, 1, 4);
        if (est[2] < 0.5) {
            throw new AssertionError("Expected high registration confidence, got " + est[2]);
        }

        // 2. Verify 54 MP (9000x6000) and 96 MP (12000x8000) tiled SR admission & streaming
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        if (!AlphaRcComputationalModes.canRunSuperResolution(9000, 6000, 256, 256, mgr)) {
            throw new AssertionError("54 MP tiled SR admission failed");
        }
        if (!AlphaRcComputationalModes.canRunSuperResolution(12000, 8000, 256, 256, mgr)) {
            throw new AssertionError("96 MP tiled SR admission failed");
        }

        // 3. Verify adaptive fusion noise reduction vs single frame
        int[] ref = new int[16];
        int[] f1 = new int[16];
        for (int i = 0; i < 16; i++) {
            ref[i] = 2000 + ((i % 2 == 0) ? 20 : -20);
            f1[i] = 2000 + ((i % 2 == 0) ? -20 : 20);
        }
        int[] fused = RawTools.combineAdaptiveRc(new int[][]{ref, f1}, 4, 4, 512, 16383, 60.0, mgr);
        double errBefore = 0.0, errAfter = 0.0;
        for (int i = 0; i < 16; i++) {
            errBefore += (ref[i] - 2000.0) * (ref[i] - 2000.0);
            errAfter += (fused[i] - 2000.0) * (fused[i] - 2000.0);
        }
        if (errAfter >= errBefore) {
            throw new AssertionError("Expected adaptive fusion to reduce noise RMS");
        }
        System.out.println("AlphaRcQualityAndPipelineTest passed (noise_var_before="
                + (errBefore / 16.0) + ", after=" + (errAfter / 16.0) + ")");
    }
}
