package com.github.ronyx2.omkamera;

import java.util.Random;

public final class AlphaRcQualityAndPipelineTest {
    public static void main(String[] args) {
        // 1. Test known fractional displacements: 0.25, 0.5, 0.75, 1.5 pixels
        final int w = 64, h = 64;
        final double[] shifts = {0.25, 0.5, 0.75, 1.5};
        for (final double trueShift : shifts) {
            AlphaRcTiledStacker.TileReader reader = new AlphaRcTiledStacker.TileReader() {
                @Override
                public void readTile(int frameIdx, int x0, int y0, int tw, int th, int[] dst) {
                    double s = (frameIdx == 1) ? trueShift : 0.0;
                    for (int y = 0; y < th; y++) {
                        double gy = y0 + y - s;
                        for (int x = 0; x < tw; x++) {
                            double gx = x0 + x - s;
                            dst[y * tw + x] = (int) Math.round(
                                    1500.0 + 400.0 * Math.sin(gx * 0.25) * Math.cos(gy * 0.25));
                        }
                    }
                }
            };
            double[] est = AlphaRcComputationalModes.estimateFractionalShift(reader, w, h, 1, 4);
            double errY = Math.abs(est[0] - trueShift);
            double errX = Math.abs(est[1] - trueShift);
            if (errY > 0.45 || errX > 0.45) {
                throw new AssertionError("Fractional shift " + trueShift + " error too high: dy="
                        + est[0] + ", dx=" + est[1]);
            }
        }

        // 2. Independent pseudo-random noise benchmark (64x64)
        Random rng = new Random(42L);
        int n = 64 * 64;
        int[] f0 = new int[n];
        int[] f1 = new int[n];
        double varSingle = 0.0;
        for (int i = 0; i < n; i++) {
            int n0 = (int) Math.round(rng.nextGaussian() * 25.0);
            int n1 = (int) Math.round(rng.nextGaussian() * 25.0);
            f0[i] = 2000 + n0;
            f1[i] = 2000 + n1;
            varSingle += (f0[i] - 2000.0) * (f0[i] - 2000.0);
        }
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        int[] fused = RawTools.combineAdaptiveRc(new int[][]{f0, f1}, 64, 64, 512, 16383, 80.0, mgr);
        double varFused = 0.0;
        for (int i = 0; i < n; i++) {
            varFused += (fused[i] - 2000.0) * (fused[i] - 2000.0);
        }
        if (varFused >= varSingle * 0.75) {
            throw new AssertionError("Expected independent noise variance reduction, got single="
                    + (varSingle / n) + ", fused=" + (varFused / n));
        }

        // 3. Actual 54 MP (9000x6000) and 96 MP (12000x8000) tiled SR execution
        for (final double scale : new double[]{1.5, 2.0}) {
            final long[] outPixels = {0L};
            AlphaRcTiledStacker.TileReader srReader = new AlphaRcTiledStacker.TileReader() {
                @Override
                public void readTile(int frameIdx, int x0, int y0, int tw, int th, int[] dst) {
                    for (int i = 0; i < tw * th; i++) dst[i] = 2000;
                }
            };
            AlphaRcTiledStacker.TileWriter srWriter = new AlphaRcTiledStacker.TileWriter() {
                @Override
                public void writeTile(int x0, int y0, int tw, int th, int[] src) {
                    outPixels[0] += (long) tw * (long) th;
                }
            };
            AlphaRcComputationalModes.reconstructSuperResTiled(
                    srReader, srWriter, 4, 6000, 4000, scale,
                    new double[][]{{0.0, 0.0}, {0.0, 0.5}, {0.5, 0.0}, {0.5, 0.5}},
                    512, 512, 16383, mgr);
            long expected = (long) Math.round(6000 * scale) * (long) Math.round(4000 * scale);
            if (outPixels[0] != expected) {
                throw new AssertionError("Expected " + expected + " SR pixels, got " + outPixels[0]);
            }
        }
        System.out.println("AlphaRcQualityAndPipelineTest passed (varSingle="
                + (varSingle / n) + ", varFused=" + (varFused / n) + ")");
    }
}
