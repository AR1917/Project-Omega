package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaCaptureModesContract (M042/M043/M047-M051/M054/M058/M059). */
public final class AlphaM041M060Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaCaptureModesContract.flashAmbientRatioValid(10.0, 5.0, 4.0), "flash ratio ok");
        check(!AlphaCaptureModesContract.flashAmbientRatioValid(10.0, 0.0, 4.0), "zero ambient rejected");

        check(AlphaCaptureModesContract.focusBracketStepCount(1.0, 2.0, 0.25, 20) == 5, "5 bracket steps");
        check(AlphaCaptureModesContract.focusBracketStepCount(1.0, 10.0, 0.1, 8) == 8, "clamped to maxFrames");

        check(Math.abs(AlphaCaptureModesContract.afAccuracyHitRate(9, 10) - 0.9) < 1e-9, "AF hit rate exact");
        check(AlphaCaptureModesContract.eyeFocusWithinTolerance(0.8, 1.5), "eye focus inside tolerance");
        check(!AlphaCaptureModesContract.eyeFocusWithinTolerance(2.0, 1.5), "eye focus outside tolerance");

        check(Math.abs(AlphaCaptureModesContract.subjectVelocityPxPerSec(3.0, 4.0, 0.5) - 10.0) < 1e-9,
                "velocity exact");
        check(AlphaCaptureModesContract.peakingAboveNoise(30.0, 5.0, 4.0), "peaking above noise");
        check(!AlphaCaptureModesContract.peakingAboveNoise(10.0, 5.0, 4.0), "peaking below noise suppressed");

        check(AlphaCaptureModesContract.apertureWithinDomain(5.6, 2.8, 11.0), "aperture in calibrated range");
        check(!AlphaCaptureModesContract.apertureWithinDomain(1.4, 2.8, 11.0), "aperture outside range");

        check(AlphaCaptureModesContract.streetActionShutterOk(1.0 / 500.0, 200.0, 0.5), "action shutter ok");
        check(!AlphaCaptureModesContract.streetActionShutterOk(1.0 / 60.0, 200.0, 0.5), "slow action shutter rejected");

        check(AlphaCaptureModesContract.macroMagnificationOk(0.5, 1.0), "macro mag ok");
        check(!AlphaCaptureModesContract.macroMagnificationOk(2.0, 1.0), "macro mag exceeds bound");

        check(Math.abs(AlphaCaptureModesContract.astroExposureLimitSec(50.0, 300.0) - 6.0) < 1e-9,
                "astro exposure limit exact");

        System.out.println("AlphaM041M060Test passed");
    }
}
