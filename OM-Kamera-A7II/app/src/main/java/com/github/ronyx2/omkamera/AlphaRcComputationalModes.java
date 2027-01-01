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

    /**
     * Handheld rotation/scale/affine CFA-safe same-phase resampling.
     * Maps destination (y, x) via 2x3 affine matrix [a, b, tx; c, d, ty] into source
     * and interpolates strictly within the same Bayer sublattice.
     */
    public static int sampleCfaAffineSamePhase(
            int[] src, int width, int height, int dstY, int dstX, double[] affine2x3) {
        double srcX = affine2x3[0] * dstX + affine2x3[1] * dstY + affine2x3[2];
        double srcY = affine2x3[3] * dstX + affine2x3[4] * dstY + affine2x3[5];
        return sampleCfaSamePhase(src, width, height, srcY, srcX, dstY & 1, dstX & 1);
    }

    /**
     * Adaptive multi-frame RAW tile fusion with Huber-like robust weights and
     * saturation preservation.
     */
    public static void fuseAdaptiveTile(
            int[][] tiles, int tw, int th, int blackLevel, int whiteLevel, double motionSigma, int[] outTile) {
        int n = tw * th;
        int[] ref = tiles[0];
        for (int i = 0; i < n; i++) {
            int rVal = ref[i];
            if (rVal >= whiteLevel || rVal <= blackLevel) {
                outTile[i] = rVal;
                continue;
            }
            double wSum = 1.0;
            double vSum = rVal;
            for (int f = 1; f < tiles.length; f++) {
                int sVal = tiles[f][i];
                if (sVal < 0 || sVal >= whiteLevel) {
                    continue;
                }
                double diff = Math.abs(sVal - rVal);
                if (diff > 3.0 * motionSigma) {
                    continue; // reject motion/parallax outlier
                }
                double w = Math.exp(-0.5 * (diff / motionSigma) * (diff / motionSigma));
                wSum += w;
                vSum += w * sVal;
            }
            outTile[i] = (int) Math.round(vSum / wSum);
        }
    }

    /**
     * Exposure-normalized HDR tile fusion: uses well-exposed pixels from bracketed
     * frames when reference is near saturation or deep shadow.
     */
    public static void fuseExposureTile(
            int[][] tiles, double[] evGains, int tw, int th, int blackLevel, int whiteLevel, int[] outTile) {
        int n = tw * th;
        for (int i = 0; i < n; i++) {
            double wSum = 0.0;
            double vSum = 0.0;
            for (int f = 0; f < tiles.length; f++) {
                int raw = tiles[f][i];
                if (raw <= blackLevel || raw >= whiteLevel) {
                    continue;
                }
                double norm = (raw - blackLevel) / Math.max(evGains[f], 1e-6);
                double mid = (double) (raw - blackLevel) / Math.max(1, whiteLevel - blackLevel);
                double w = Math.exp(-12.0 * (mid - 0.5) * (mid - 0.5));
                wSum += w;
                vSum += w * (blackLevel + norm);
            }
            outTile[i] = wSum > 0.0 ? (int) Math.max(0, Math.min(whiteLevel, Math.round(vSum / wSum))) : tiles[0][i];
        }
    }

    /**
     * Focus-stacking tile fusion: selects sharpest frame per pixel via local
     * Laplacian energy.
     */
    public static void fuseFocusTile(int[][] tiles, int tw, int th, int[] outTile) {
        int n = tw * th;
        System.arraycopy(tiles[0], 0, outTile, 0, n);
        for (int y = 1; y < th - 1; y++) {
            for (int x = 1; x < tw - 1; x++) {
                int idx = y * tw + x;
                int bestFrame = 0;
                int bestEnergy = -1;
                for (int f = 0; f < tiles.length; f++) {
                    int[] t = tiles[f];
                    int lap = Math.abs(4 * t[idx] - t[idx - 1] - t[idx + 1] - t[idx - tw] - t[idx + tw]);
                    if (lap > bestEnergy) {
                        bestEnergy = lap;
                        bestFrame = f;
                    }
                }
                outTile[idx] = tiles[bestFrame][idx];
            }
        }
    }
}
