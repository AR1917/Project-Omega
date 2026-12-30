package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for M031 (motion window), M034 (rolling-shutter safety),
 * M035 (empirical SNR scaling), and M039 (HDR clipping & bracket planning).
 * Zero Android dependencies.
 */
public final class AlphaCaptureRestoreContract {
    private AlphaCaptureRestoreContract() {
    }

    /** M031/M032: True when the trailing window of motion readings stays within budget. */
    public static boolean stableWindowReady(double[] recentMotionPx, double maxMotionPx, int requiredSamples) {
        if (recentMotionPx == null || requiredSamples <= 0 || recentMotionPx.length < requiredSamples
                || !Double.isFinite(maxMotionPx) || maxMotionPx <= 0.0) {
            return false;
        }
        int start = recentMotionPx.length - requiredSamples;
        for (int i = start; i < recentMotionPx.length; i++) {
            double v = recentMotionPx[i];
            if (!Double.isFinite(v) || v < 0.0 || v > maxMotionPx) {
                return false;
            }
        }
        return true;
    }

    /** M034: Reject row-dependent shift profiles that risk folding or severe stretching. */
    public static boolean rowShiftFoldSafe(double[] rowShiftsPx, double maxSlopePxPerRow) {
        if (rowShiftsPx == null || rowShiftsPx.length < 2
                || !Double.isFinite(maxSlopePxPerRow) || maxSlopePxPerRow <= 0.0) {
            return false;
        }
        for (int i = 0; i < rowShiftsPx.length; i++) {
            if (!Double.isFinite(rowShiftsPx[i])) {
                return false;
            }
            if (i > 0 && Math.abs(rowShiftsPx[i] - rowShiftsPx[i - 1]) > maxSlopePxPerRow) {
                return false;
            }
        }
        return true;
    }

    /** M035: Empirical noise reduction gain (refNoiseRms / fusedNoiseRms). */
    public static double empiricalSnrGain(double refNoiseRms, double fusedNoiseRms) {
        if (!Double.isFinite(refNoiseRms) || !Double.isFinite(fusedNoiseRms)
                || refNoiseRms <= 0.0 || fusedNoiseRms <= 0.0) {
            return 0.0;
        }
        return refNoiseRms / fusedNoiseRms;
    }

    /** M039: Clipped sample fraction for a single CFA channel or frame. */
    public static double channelClippingRisk(int clippedCount, int totalCount) {
        if (clippedCount < 0 || totalCount <= 0 || clippedCount > totalCount) {
            return 1.0;
        }
        return (double) clippedCount / totalCount;
    }

    /** M039: True when base clipping or shadow noise warrants an HDR bracket frame. */
    public static boolean hdrBracketNeeded(double baseClipRisk, double shadowNoiseRatio,
                                           double maxClipRisk, double maxShadowNoiseRatio) {
        if (!Double.isFinite(baseClipRisk) || !Double.isFinite(shadowNoiseRatio)) {
            return false;
        }
        return baseClipRisk > maxClipRisk || shadowNoiseRatio > maxShadowNoiseRatio;
    }
}
