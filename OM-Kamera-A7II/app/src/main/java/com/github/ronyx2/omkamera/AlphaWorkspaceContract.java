package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for M064 (mosaic overlap), M076 (master outputs),
 * M077 (burst grouping), M078 (native loupe bounds), M079 (capture quality feedback),
 * and M080 (composite RAW NR frame-count admission). Zero Android dependencies.
 */
public final class AlphaWorkspaceContract {
    private AlphaWorkspaceContract() {
    }

    /** M064: True if mosaic tile overlap meets minimum threshold. */
    public static boolean mosaicOverlapSufficient(double overlapFraction, double minOverlap) {
        if (!Double.isFinite(overlapFraction) || !Double.isFinite(minOverlap)
                || minOverlap <= 0.0 || minOverlap > 1.0) {
            return false;
        }
        return overlapFraction >= minOverlap && overlapFraction <= 1.0;
    }

    /** M076: Basic master export integrity check (non-empty payload + 64-hex SHA-256). */
    public static boolean masterOutputValid(long byteSize, String sha256) {
        if (byteSize <= 0L || sha256 == null || sha256.length() != 64) {
            return false;
        }
        for (int i = 0; i < 64; i++) {
            char c = sha256.charAt(i);
            boolean hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
            if (!hex) {
                return false;
            }
        }
        return true;
    }

    /** M077: True if consecutive captures belong to the same burst time window. */
    public static boolean sameBurstWindow(long prevMs, long currMs, long maxGapMs) {
        if (maxGapMs < 0L || currMs < prevMs) {
            return false;
        }
        return (currMs - prevMs) <= maxGapMs;
    }

    /** M078: Verify native-resolution 100% loupe crop stays strictly in bounds. */
    public static boolean loupeCropInBounds(int width, int height, int cropX, int cropY, int cropSize) {
        if (width <= 0 || height <= 0 || cropSize <= 0 || cropX < 0 || cropY < 0) {
            return false;
        }
        return (long) cropX + cropSize <= width && (long) cropY + cropSize <= height;
    }

    /** M079: Return deterministic capture-quality feedback reason code. */
    public static String qualityFeedbackReason(boolean clipped, boolean blurred, boolean lowSupport) {
        if (clipped) {
            return "highlight_clipped";
        }
        if (blurred) {
            return "motion_or_focus_blur";
        }
        if (lowSupport) {
            return "insufficient_stack_support";
        }
        return "ok";
    }

    /** M080: Check requested composite RAW NR frame count against verified backend limit. */
    public static boolean compositeNrFrameCountValid(int frames, int backendMaxFrames) {
        return frames >= 2 && backendMaxFrames >= 2 && frames <= backendMaxFrames;
    }
}
