package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for capture modes M042, M043, M047-M051, M054, M058, and M059.
 * Zero Android dependencies.
 */
public final class AlphaCaptureModesContract {
    private AlphaCaptureModesContract() {
    }

    /** M042: Validate flash-to-ambient energy ratio stays bounded. */
    public static boolean flashAmbientRatioValid(double flashPower, double ambientLevel, double maxRatio) {
        if (!Double.isFinite(flashPower) || !Double.isFinite(ambientLevel) || !Double.isFinite(maxRatio)
                || flashPower < 0.0 || ambientLevel <= 0.0 || maxRatio <= 0.0) {
            return false;
        }
        return (flashPower / ambientLevel) <= maxRatio;
    }

    /** M043: Compute required focus bracket steps clamped to maxFrames (0 if invalid). */
    public static int focusBracketStepCount(double nearM, double farM, double maxDofStepM, int maxFrames) {
        if (!Double.isFinite(nearM) || !Double.isFinite(farM) || !Double.isFinite(maxDofStepM)
                || nearM <= 0.0 || farM < nearM || maxDofStepM <= 0.0 || maxFrames < 1) {
            return 0;
        }
        int needed = (int) Math.ceil((farM - nearM) / maxDofStepM) + 1;
        return Math.min(needed, maxFrames);
    }

    /** M047: AF accuracy hit rate in [0, 1]. */
    public static double afAccuracyHitRate(int inFocusCount, int totalCount) {
        if (inFocusCount < 0 || totalCount <= 0 || inFocusCount > totalCount) {
            return 0.0;
        }
        return (double) inFocusCount / totalCount;
    }

    /** M048: Check eye-focus position error against allowed pixel tolerance. */
    public static boolean eyeFocusWithinTolerance(double eyeErrorPx, double maxErrorPx) {
        if (!Double.isFinite(eyeErrorPx) || !Double.isFinite(maxErrorPx) || eyeErrorPx < 0.0 || maxErrorPx < 0.0) {
            return false;
        }
        return eyeErrorPx <= maxErrorPx;
    }

    /** M049: Image-space subject velocity magnitude in pixels/second. */
    public static double subjectVelocityPxPerSec(double dxPx, double dyPx, double dtSec) {
        if (!Double.isFinite(dxPx) || !Double.isFinite(dyPx) || !Double.isFinite(dtSec) || dtSec <= 0.0) {
            return 0.0;
        }
        return Math.hypot(dxPx, dyPx) / dtSec;
    }

    /** M050: Noise-gated focus peaking predicate. */
    public static boolean peakingAboveNoise(double gradMag, double noiseFloor, double kSigma) {
        if (!Double.isFinite(gradMag) || !Double.isFinite(noiseFloor) || !Double.isFinite(kSigma)
                || noiseFloor < 0.0 || kSigma <= 0.0) {
            return false;
        }
        return gradMag > noiseFloor * kSigma;
    }

    /** M051: Verify aperture sits inside calibrated lens domain. */
    public static boolean apertureWithinDomain(double aperture, double minF, double maxF) {
        if (!Double.isFinite(aperture) || !Double.isFinite(minF) || !Double.isFinite(maxF)
                || minF <= 0.0 || maxF < minF) {
            return false;
        }
        return aperture >= minF && aperture <= maxF;
    }

    /** M054: Verify street-action shutter freezes motion within maxBlurPx. */
    public static boolean streetActionShutterOk(double shutterSec, double speedPxPerSec, double maxBlurPx) {
        if (!Double.isFinite(shutterSec) || !Double.isFinite(speedPxPerSec) || !Double.isFinite(maxBlurPx)
                || shutterSec <= 0.0 || speedPxPerSec < 0.0 || maxBlurPx <= 0.0) {
            return false;
        }
        return shutterSec * speedPxPerSec <= maxBlurPx;
    }

    /** M058: Check modeled macro magnification against calibrated bound. */
    public static boolean macroMagnificationOk(double magnification, double maxSupportedMag) {
        if (!Double.isFinite(magnification) || !Double.isFinite(maxSupportedMag)
                || magnification <= 0.0 || maxSupportedMag <= 0.0) {
            return false;
        }
        return magnification <= maxSupportedMag;
    }

    /** M059: Conservative untrailed astro exposure limit (ruleNumerator / focalMm). */
    public static double astroExposureLimitSec(double focalMm, double ruleNumerator) {
        if (!Double.isFinite(focalMm) || !Double.isFinite(ruleNumerator)
                || focalMm <= 0.0 || ruleNumerator <= 0.0) {
            return 0.0;
        }
        return ruleNumerator / focalMm;
    }
}
