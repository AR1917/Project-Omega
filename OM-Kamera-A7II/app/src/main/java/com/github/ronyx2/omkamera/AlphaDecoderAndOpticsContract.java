package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for M024 (RAW decoder integrity), M029 (vignetting gain cap),
 * and M030 (focus breathing scale bounds). Zero Android dependencies.
 */
public final class AlphaDecoderAndOpticsContract {
    public static final int COMPRESSION_UNCOMPRESSED = 1;
    public static final int COMPRESSION_SONY_COMPRESSED = 32767;

    private AlphaDecoderAndOpticsContract() {
    }

    /** M024: Accept only documented uncompressed or Sony compressed ARW compression tags. */
    public static boolean isSupportedCompression(int compressionTag) {
        return compressionTag == COMPRESSION_UNCOMPRESSED
                || compressionTag == COMPRESSION_SONY_COMPRESSED;
    }

    /** M024: Verify row stride and total buffer length safely cover active sensor rows. */
    public static boolean rowStrideValid(int width, int height, int stride, int bufferBytes, int bytesPerSample) {
        if (width <= 0 || height <= 0 || stride < width || bytesPerSample <= 0 || bufferBytes < 0) {
            return false;
        }
        long required = (long) height * (long) stride * (long) bytesPerSample;
        return bufferBytes >= required;
    }

    /** M024: Verify exported crop fits strictly inside decoded active sensor dimensions. */
    public static boolean cropFitsDecoded(int decodedW, int decodedH, int cropX, int cropY, int cropW, int cropH) {
        if (decodedW <= 0 || decodedH <= 0 || cropW <= 0 || cropH <= 0 || cropX < 0 || cropY < 0) {
            return false;
        }
        return (long) cropX + cropW <= decodedW && (long) cropY + cropH <= decodedH;
    }

    /** M029: Cap radial vignetting gain between 1.0 and maxGain. */
    public static double vignettingGainCapped(double rawGain, double maxGain) {
        if (!Double.isFinite(rawGain) || !Double.isFinite(maxGain) || maxGain < 1.0) {
            return 1.0;
        }
        if (rawGain < 1.0) {
            return 1.0;
        }
        return Math.min(rawGain, maxGain);
    }

    /** M030: Reject extreme or non-finite focus-breathing scale factors. */
    public static boolean breathingScaleValid(double scale, double minScale, double maxScale) {
        if (!Double.isFinite(scale) || !Double.isFinite(minScale) || !Double.isFinite(maxScale)) {
            return false;
        }
        return minScale > 0.0 && scale >= minScale && scale <= maxScale;
    }
}
