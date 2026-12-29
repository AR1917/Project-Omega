package com.github.ronyx2.omkamera;

/**
 * Hyperfocal distance and depth-of-field calculator (#42).
 * Full-frame Sony ILCE-7M2 default circle of confusion: 0.030 mm.
 */
public final class AlphaHyperfocal {
    public static final double FULL_FRAME_COC_MM = 0.030;

    public static final class Dof {
        public final double hyperfocalMeters;
        public final double nearMeters;
        public final double farMeters; // Double.POSITIVE_INFINITY when beyond hyperfocal

        Dof(double hyperfocalMeters, double nearMeters, double farMeters) {
            this.hyperfocalMeters = hyperfocalMeters;
            this.nearMeters = nearMeters;
            this.farMeters = farMeters;
        }
    }

    private AlphaHyperfocal() {
    }

    public static double hyperfocalMeters(double focalMm, double fStop, double cocMm) {
        if (focalMm <= 0.0 || fStop <= 0.0 || cocMm <= 0.0) {
            throw new IllegalArgumentException("Optical parameters must be positive");
        }
        double hMm = (focalMm * focalMm) / (fStop * cocMm) + focalMm;
        return hMm / 1000.0;
    }

    public static Dof compute(double focalMm, double fStop, double focusMeters, double cocMm) {
        if (focusMeters <= 0.0) {
            throw new IllegalArgumentException("focusMeters must be positive");
        }
        double hMm = (focalMm * focalMm) / (fStop * cocMm) + focalMm;
        double sMm = focusMeters * 1000.0;
        double denomNear = hMm + (sMm - focalMm);
        double nearM = (hMm * sMm) / Math.max(denomNear, 1e-6) / 1000.0;
        double denomFar = hMm - sMm;
        double farM = denomFar <= 1e-6 ? Double.POSITIVE_INFINITY : (hMm * sMm) / denomFar / 1000.0;
        return new Dof(hMm / 1000.0, nearM, farM);
    }
}
