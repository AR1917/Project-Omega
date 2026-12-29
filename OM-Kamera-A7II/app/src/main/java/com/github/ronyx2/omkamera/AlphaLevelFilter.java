package com.github.ronyx2.omkamera;

/**
 * Low-pass smoothing filter for electronic spirit level pitch & roll readings (#41).
 * Host-testable with zero Android dependencies.
 */
public final class AlphaLevelFilter {
    private final double alpha;
    private boolean initialized = false;
    private double pitchDeg = 0.0;
    private double rollDeg = 0.0;

    public AlphaLevelFilter(double alpha) {
        if (Double.isNaN(alpha) || alpha <= 0.0 || alpha > 1.0) {
            throw new IllegalArgumentException("alpha must be in (0, 1]");
        }
        this.alpha = alpha;
    }

    public void update(double rawPitchDeg, double rawRollDeg) {
        if (!Double.isFinite(rawPitchDeg) || !Double.isFinite(rawRollDeg)) {
            throw new IllegalArgumentException("pitch and roll must be finite");
        }
        if (!initialized) {
            this.pitchDeg = rawPitchDeg;
            this.rollDeg = rawRollDeg;
            this.initialized = true;
            return;
        }
        this.pitchDeg = alpha * rawPitchDeg + (1.0 - alpha) * this.pitchDeg;
        this.rollDeg = alpha * rawRollDeg + (1.0 - alpha) * this.rollDeg;
    }

    public double pitchDeg() {
        return pitchDeg;
    }

    public double rollDeg() {
        return rollDeg;
    }

    public void reset() {
        initialized = false;
        pitchDeg = 0.0;
        rollDeg = 0.0;
    }
}
