package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaDecoderAndOpticsContract (M024/M029/M030). */
public final class AlphaM024M030Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaDecoderAndOpticsContract.isSupportedCompression(1), "uncompressed supported");
        check(AlphaDecoderAndOpticsContract.isSupportedCompression(32767), "Sony compressed supported");
        check(!AlphaDecoderAndOpticsContract.isSupportedCompression(99), "unknown compression rejected");

        check(AlphaDecoderAndOpticsContract.rowStrideValid(6024, 4024, 6024, 6024 * 4024 * 2, 2), "valid stride accepted");
        check(!AlphaDecoderAndOpticsContract.rowStrideValid(6024, 4024, 6000, 6024 * 4024 * 2, 2), "short stride rejected");
        check(!AlphaDecoderAndOpticsContract.rowStrideValid(6024, 4024, 6024, 1024, 2), "truncated buffer rejected");

        check(AlphaDecoderAndOpticsContract.cropFitsDecoded(6024, 4024, 12, 12, 6000, 4000), "crop fits decoded");
        check(!AlphaDecoderAndOpticsContract.cropFitsDecoded(6024, 4024, 100, 12, 6000, 4000), "oversized crop rejected");

        check(AlphaDecoderAndOpticsContract.vignettingGainCapped(5.0, 2.5) == 2.5, "vignetting gain capped");
        check(AlphaDecoderAndOpticsContract.vignettingGainCapped(0.5, 2.5) == 1.0, "vignetting gain floored");
        check(AlphaDecoderAndOpticsContract.vignettingGainCapped(Double.NaN, 2.5) == 1.0, "NaN gain safe");

        check(AlphaDecoderAndOpticsContract.breathingScaleValid(1.02, 0.9, 1.1), "valid breathing scale accepted");
        check(!AlphaDecoderAndOpticsContract.breathingScaleValid(1.5, 0.9, 1.1), "extreme breathing scale rejected");
        check(!AlphaDecoderAndOpticsContract.breathingScaleValid(Double.NaN, 0.9, 1.1), "NaN breathing scale rejected");

        System.out.println("AlphaM024M030Test passed");
    }
}
