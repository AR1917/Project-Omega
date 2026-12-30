package com.github.ronyx2.omkamera;

/**
 * Host-testable sensor calibration contracts for M021-M023
 * (clipped-sample exclusion, domain bounds, shot/read inverse-variance weight,
 * uncertainty propagation, and defect-map stability). Zero Android dependencies.
 */
public final class AlphaSensorCalibrationContract {
    private AlphaSensorCalibrationContract() {
    }

    /** M021: Exclude visibly clipped codes >= white from merge accumulation. */
    public static boolean sampleUsableForMerge(int code, int black, int white) {
        return white > black && code >= 0 && code < white;
    }

    /** M021: Check whether an ISO/exposure calibration lookup lies inside its qualified domain. */
    public static boolean withinCalibrationDomain(int iso, int minIso, int maxIso,
                                                  double shutterSec, double minShutterSec, double maxShutterSec) {
        if (minIso <= 0 || maxIso < minIso || !Double.isFinite(shutterSec)
                || minShutterSec <= 0.0 || maxShutterSec < minShutterSec) {
            return false;
        }
        return iso >= minIso && iso <= maxIso
                && shutterSec >= minShutterSec && shutterSec <= maxShutterSec;
    }

    /** M022: Shot + read inverse-variance weight, bounded safely. */
    public static double inverseVarianceWeight(double signalDn, double readVarDn2, double shotGain) {
        if (!Double.isFinite(signalDn) || !Double.isFinite(readVarDn2) || !Double.isFinite(shotGain)
                || readVarDn2 < 0.0 || shotGain < 0.0) {
            return 0.0;
        }
        double var = readVarDn2 + shotGain * Math.max(0.0, signalDn);
        return var > 1e-6 ? 1.0 / var : 1e6;
    }

    /** M022: Downweight observation by calibration relative uncertainty. */
    public static double propagateUncertainty(double baseWeight, double calRelError) {
        if (!Double.isFinite(baseWeight) || !Double.isFinite(calRelError) || baseWeight < 0.0) {
            return 0.0;
        }
        double e = Math.max(0.0, calRelError);
        return baseWeight / (1.0 + e * e);
    }

    /** M023: Jaccard overlap measuring defect stability across ISO/exposure conditions. */
    public static double defectStabilityJaccard(boolean[] maskA, boolean[] maskB) {
        if (maskA == null || maskB == null || maskA.length != maskB.length) {
            return 0.0;
        }
        int inter = 0;
        int union = 0;
        for (int i = 0; i < maskA.length; i++) {
            if (maskA[i] || maskB[i]) {
                union++;
                if (maskA[i] && maskB[i]) {
                    inter++;
                }
            }
        }
        return union == 0 ? 1.0 : (double) inter / union;
    }
}
