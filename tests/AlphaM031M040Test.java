package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaCaptureRestoreContract (M031/M034/M035/M039). */
public final class AlphaM031M040Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaCaptureRestoreContract.stableWindowReady(new double[] { 4.0, 0.4, 0.2, 0.3 }, 1.0, 3),
                "trailing calm window accepted");
        check(!AlphaCaptureRestoreContract.stableWindowReady(new double[] { 0.2, 0.3, 1.5 }, 1.0, 3),
                "noisy trailing frame blocks window");

        check(AlphaCaptureRestoreContract.rowShiftFoldSafe(new double[] { 0.0, 0.2, 0.4 }, 0.5),
                "smooth row shift accepted");
        check(!AlphaCaptureRestoreContract.rowShiftFoldSafe(new double[] { 0.0, 1.5, 0.0 }, 0.5),
                "folding row shift rejected");

        check(Math.abs(AlphaCaptureRestoreContract.empiricalSnrGain(10.0, 5.0) - 2.0) < 1e-9,
                "empirical SNR gain exact");
        check(AlphaCaptureRestoreContract.empiricalSnrGain(10.0, 0.0) == 0.0, "zero denominator safe");

        check(Math.abs(AlphaCaptureRestoreContract.channelClippingRisk(10, 100) - 0.1) < 1e-9,
                "clipping risk exact");
        check(AlphaCaptureRestoreContract.hdrBracketNeeded(0.02, 0.1, 0.005, 0.25), "highlight clipping triggers bracket");
        check(!AlphaCaptureRestoreContract.hdrBracketNeeded(0.0, 0.1, 0.005, 0.25), "clean base needs no bracket");

        System.out.println("AlphaM031M040Test passed");
    }
}
