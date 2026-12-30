package com.github.ronyx2.omkamera;

/**
 * Shared geometry, parallax, overlap, radiometry, and effective-sample contracts
 * for M003, M007, M009, M010, M011, and M015 (zero Android dependencies).
 */
public final class AlphaGeometryContract {
    private AlphaGeometryContract() {
    }

    /** M003: Forward-backward translation consistency check. */
    public static boolean forwardBackwardOk(double dyFwd, double dxFwd, double dyBwd, double dxBwd, double tolPx) {
        if (!Double.isFinite(dyFwd) || !Double.isFinite(dxFwd)
                || !Double.isFinite(dyBwd) || !Double.isFinite(dxBwd)
                || !Double.isFinite(tolPx) || tolPx < 0.0) {
            return false;
        }
        double err = Math.hypot(dyFwd + dyBwd, dxFwd + dxBwd);
        return err <= tolPx;
    }

    /** M007: Parallax safety check against calibrated median and p95 tile residual limits. */
    public static boolean isParallaxSafe(double medianErrPx, double p95ErrPx, double maxMedianPx, double maxP95Px) {
        if (!Double.isFinite(medianErrPx) || !Double.isFinite(p95ErrPx)
                || !Double.isFinite(maxMedianPx) || !Double.isFinite(maxP95Px)
                || medianErrPx < 0.0 || p95ErrPx < 0.0) {
            return false;
        }
        return medianErrPx <= maxMedianPx && p95ErrPx <= maxP95Px;
    }

    /** M009: Compute valid-pixel overlap fraction. */
    public static double overlapFraction(boolean[] valid) {
        if (valid == null || valid.length == 0) {
            return 0.0;
        }
        int ok = 0;
        for (boolean v : valid) {
            if (v) {
                ok++;
            }
        }
        return (double) ok / valid.length;
    }

    /** M010: Check aperture compatibility and bounded linear radiometric gain. */
    public static boolean radiometricCompatible(double apertureA, double apertureB, double apertureRelTol,
                                                double gain, double minGain, double maxGain) {
        if (!Double.isFinite(apertureA) || !Double.isFinite(apertureB) || apertureA <= 0.0 || apertureB <= 0.0) {
            return false;
        }
        if (!Double.isFinite(gain) || !Double.isFinite(minGain) || !Double.isFinite(maxGain)) {
            return false;
        }
        if (Math.abs(apertureA - apertureB) > Math.max(apertureA, apertureB) * Math.max(0.0, apertureRelTol)) {
            return false;
        }
        return gain >= minGain && gain <= maxGain;
    }

    /** M011: Kish effective sample count N_eff = (sum w)^2 / sum(w^2). */
    public static double effectiveSampleCount(double[] weights) {
        if (weights == null || weights.length == 0) {
            return 0.0;
        }
        double sum = 0.0;
        double sq = 0.0;
        for (double w : weights) {
            if (Double.isFinite(w) && w > 0.0) {
                sum += w;
                sq += w * w;
            }
        }
        return sq > 0.0 ? (sum * sum) / sq : 0.0;
    }

    /** M015: Per-band auxiliary fusion weight from uncertainty and threshold. */
    public static double bandWeight(double uncertainty, double threshold) {
        if (!Double.isFinite(uncertainty) || !Double.isFinite(threshold) || uncertainty < 0.0 || threshold <= 0.0) {
            return 0.0;
        }
        double w = 1.0 - (uncertainty / threshold);
        if (w < 0.0) {
            return 0.0;
        }
        return w > 1.0 ? 1.0 : w;
    }
}
