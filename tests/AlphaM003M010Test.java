package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaGeometryContract (M003/M007/M009/M010/M011/M015). */
public final class AlphaM003M010Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaGeometryContract.forwardBackwardOk(1.0, -2.0, -1.05, 2.02, 0.1), "consistent FB accepted");
        check(!AlphaGeometryContract.forwardBackwardOk(1.0, 0.0, 1.0, 0.0, 0.25), "inconsistent FB rejected");
        check(!AlphaGeometryContract.forwardBackwardOk(Double.NaN, 0.0, 0.0, 0.0, 0.25), "NaN FB rejected");

        check(AlphaGeometryContract.isParallaxSafe(0.08, 0.20, 0.10, 0.25), "safe parallax accepted");
        check(!AlphaGeometryContract.isParallaxSafe(19.87, 75.60, 0.10, 0.25), "DSC00626/27-like parallax rejected");

        check(Math.abs(AlphaGeometryContract.overlapFraction(new boolean[] { true, true, false, true }) - 0.75) < 1e-9,
                "overlap fraction exact");
        check(AlphaGeometryContract.overlapFraction(null) == 0.0, "null overlap safe");

        check(AlphaGeometryContract.radiometricCompatible(5.6, 5.6, 0.02, 1.05, 0.91, 1.09), "matched exposure accepted");
        check(!AlphaGeometryContract.radiometricCompatible(2.8, 5.6, 0.02, 1.0, 0.91, 1.09), "aperture mismatch rejected");

        check(Math.abs(AlphaGeometryContract.effectiveSampleCount(new double[] { 1.0, 1.0, 1.0, 1.0 }) - 4.0) < 1e-9,
                "equal weights N_eff == N");
        check(Math.abs(AlphaGeometryContract.effectiveSampleCount(new double[] { 1.0, 0.0, Double.NaN }) - 1.0) < 1e-9,
                "invalid weights ignored in N_eff");

        check(Math.abs(AlphaGeometryContract.bandWeight(0.25, 1.0) - 0.75) < 1e-9, "band weight linear taper");
        check(AlphaGeometryContract.bandWeight(2.0, 1.0) == 0.0, "high uncertainty zeroes band weight");

        System.out.println("AlphaM003M010Test passed");
    }
}
