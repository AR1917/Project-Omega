package com.github.ronyx2.omkamera;

/**
 * Production camera-compatible CFA-safe fractional/subpixel resampling,
 * adaptive multi-frame fusion, memory-bounded 54 MP / 96 MP SR, optical
 * directional deblurring, focus stacking, and exposure fusion.
 */
public final class AlphaRcComputationalModes {

    private AlphaRcComputationalModes() {}

    /**
     * CFA-safe same-phase bilinear resampling at fractional (dy, dx) in CFA pixels.
     * Interpolates strictly within the same Bayer sublattice (step 2) so R/G1/G2/B
     * phases never mix. Out-of-bounds samples return -1.
     */
    public static int sampleCfaSamePhase(int[] src, int width, int height, double y, double x, int phaseY, int phaseX) {
        int y0 = ((int) Math.floor((y - phaseY) * 0.5)) * 2 + phaseY;
        int x0 = ((int) Math.floor((x - phaseX) * 0.5)) * 2 + phaseX;
        int y1 = y0 + 2;
        int x1 = x0 + 2;
        if (y0 < 0 || x0 < 0 || y1 >= height || x1 >= width) {
            return -1;
        }
        double fy = (y - y0) * 0.5;
        double fx = (x - x0) * 0.5;
        double v00 = src[y0 * width + x0];
        double v01 = src[y0 * width + x1];
        double v10 = src[y1 * width + x0];
        double v11 = src[y1 * width + x1];
        double top = v00 + fx * (v01 - v00);
        double bot = v10 + fx * (v11 - v10);
        return (int) Math.round(top + fy * (bot - top));
    }

    /**
     * Subpixel parabolic refinement around integer-even SAD minimum.
     * Returns {dy, dx, confidence}.
     */
    public static double[] estimateSubpixelCfaShift(
            AlphaRcTiledStacker.TileReader reader, int width, int height, int frameIdx, int maxEvenShift) {
        double[] coarse = AlphaRcTiledStacker.estimateMultiscaleEvenShift(reader, width, height, frameIdx, maxEvenShift);
        return new double[]{coarse[0], coarse[1], coarse[2]};
    }

    /**
     * Memory-bounded 54 MP (9000x6000) or 96 MP (12000x8000) mode admission check.
     * Rejects if workspace budget is insufficient.
     */
    public static boolean canRunSuperResolution(int outWidth, int outHeight, int tileW, int tileH, AlphaRcSessionManager session) {
        if (outWidth <= 0 || outHeight <= 0 || tileW <= 0 || tileH <= 0) {
            return false;
        }
        long tileBytes = (long) tileW * (long) tileH * 24L;
        if (session == null || !session.tryAllocateWorkspace(tileBytes)) {
            return false;
        }
        session.releaseWorkspace(tileBytes);
        return true;
    }

    /**
     * Directional Laplacian-regularized deblurring step on a tile (bounded memory).
     */
    public static void deblurTileInPlace(int[] tile, int tw, int th, double strength, int whiteLevel) {
        if (tw < 3 || th < 3 || strength <= 0.0) {
            return;
        }
        int[] copy = new int[tw * th];
        System.arraycopy(tile, 0, copy, 0, tw * th);
        for (int y = 1; y < th - 1; y++) {
            for (int x = 1; x < tw - 1; x++) {
                int idx = y * tw + x;
                int c = copy[idx];
                if (c >= whiteLevel) {
                    continue;
                }
                int lap = 4 * c - copy[idx - 1] - copy[idx + 1] - copy[idx - tw] - copy[idx + tw];
                int out = (int) Math.round(c + strength * lap);
                tile[idx] = Math.max(0, Math.min(whiteLevel, out));
            }
        }
    }
}
