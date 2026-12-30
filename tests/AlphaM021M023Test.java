package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaSensorCalibrationContract (M021-M023). */
public final class AlphaM021M023Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaSensorCalibrationContract.sampleUsableForMerge(1000, 512, 16383), "unclipped sample usable");
        check(!AlphaSensorCalibrationContract.sampleUsableForMerge(16383, 512, 16383), "clipped sample excluded");

        check(AlphaSensorCalibrationContract.withinCalibrationDomain(400, 100, 6400, 0.01, 0.001, 1.0),
                "in-domain calibration accepted");
        check(!AlphaSensorCalibrationContract.withinCalibrationDomain(12800, 100, 6400, 0.01, 0.001, 1.0),
                "out-of-domain ISO rejected");

        double wDark = AlphaSensorCalibrationContract.inverseVarianceWeight(0.0, 10.0, 1.0);
        double wBright = AlphaSensorCalibrationContract.inverseVarianceWeight(100.0, 10.0, 1.0);
        check(wDark > wBright, "shot noise lowers bright-pixel weight");

        check(Math.abs(AlphaSensorCalibrationContract.propagateUncertainty(1.0, 0.5) - 0.8) < 1e-9,
                "uncertainty propagation exact");

        check(Math.abs(AlphaSensorCalibrationContract.defectStabilityJaccard(
                new boolean[] { true, true, false },
                new boolean[] { true, false, true }) - (1.0 / 3.0)) < 1e-9, "Jaccard exact");
        check(AlphaSensorCalibrationContract.defectStabilityJaccard(
                new boolean[] { false, false },
                new boolean[] { false, false }) == 1.0, "empty masks agree");

        System.out.println("AlphaM021M023Test passed");
    }
}
