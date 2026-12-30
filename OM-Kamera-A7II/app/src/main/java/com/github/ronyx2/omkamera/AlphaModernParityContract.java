package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for M081, M083-M095 (modern Sony parity distinctions,
 * bounded pre-capture, flicker detection, resource/thermal budgets, and safe
 * job/transaction contracts). Zero Android dependencies.
 */
public final class AlphaModernParityContract {
    private AlphaModernParityContract() {
    }

    /** M081: Composite HDR frame count must be within verified backend capacity. */
    public static boolean compositeHdrSupported(int frames, int backendMax) {
        return frames >= 2 && backendMax >= 2 && frames <= backendMax;
    }

    /** M083: Never claim hardware pixel-shift actuation unless explicitly verified on device. */
    public static boolean claimHardwarePixelShift(boolean actuatorVerifiedOnDevice) {
        return actuatorVerifiedOnDevice;
    }

    /** M084: Bounded pre-capture preview ring capacity check. */
    public static boolean preCaptureBufferWithinCap(int queuedFrames, int maxFrames, long queuedBytes, long maxBytes) {
        if (queuedFrames < 0 || maxFrames <= 0 || queuedBytes < 0L || maxBytes <= 0L) {
            return false;
        }
        return queuedFrames <= maxFrames && queuedBytes <= maxBytes;
    }

    /** M085: Accept subject recognition ROI only above calibrated confidence threshold. */
    public static boolean subjectRecognitionTrusted(double confidence, double minConfidence) {
        if (!Double.isFinite(confidence) || !Double.isFinite(minConfidence) || minConfidence <= 0.0) {
            return false;
        }
        return confidence >= minConfidence && confidence <= 1.0;
    }

    /** M086: Flag possible artificial-light flicker from normalized brightness swing. */
    public static boolean flickerDetected(double minMean, double maxMean, double relThreshold) {
        if (!Double.isFinite(minMean) || !Double.isFinite(maxMean) || !Double.isFinite(relThreshold)
                || minMean <= 0.0 || maxMean < minMean || relThreshold <= 0.0) {
            return false;
        }
        return ((maxMean - minMean) / minMean) > relThreshold;
    }

    /** M087: True when pixel exceeds zebra highlight warning threshold. */
    public static boolean zebraTriggered(int code, int threshold) {
        return threshold > 0 && code >= threshold;
    }

    /** M089/M090: Check streaming strip working-set bytes against heap/budget cap. */
    public static boolean workingSetFits(long stripBytes, long availableBytes, double maxFraction) {
        if (stripBytes < 0L || availableBytes <= 0L || !Double.isFinite(maxFraction)
                || maxFraction <= 0.0 || maxFraction > 1.0) {
            return false;
        }
        return stripBytes <= (long) (availableBytes * maxFraction);
    }

    /** M091: Compare native vs Java kernel output within maxAbsTol. */
    public static boolean nativeParityOk(int javaValue, int nativeValue, int maxAbsTol) {
        return maxAbsTol >= 0 && Math.abs((long) javaValue - (long) nativeValue) <= maxAbsTol;
    }

    /** M092/M093: Job is cleanly finalized only if cancelled/completed AND settings restored. */
    public static boolean jobCleanlyFinalized(boolean terminalState, boolean settingsRestored) {
        return terminalState && settingsRestored;
    }

    /** M095: Thermal and latency admission check before starting a heavy burst. */
    public static boolean thermalAndLatencyOk(int tempC, int maxTempC, long latencyMs, long maxLatencyMs) {
        return maxTempC > 0 && maxLatencyMs > 0L && tempC <= maxTempC && latencyMs >= 0L && latencyMs <= maxLatencyMs;
    }
}
