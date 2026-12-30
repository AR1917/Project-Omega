package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaModernParityContract (M081, M083-M095). */
public final class AlphaM081M100Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaModernParityContract.compositeHdrSupported(4, 8), "4-frame HDR supported");
        check(!AlphaModernParityContract.compositeHdrSupported(16, 8), "16-frame HDR blocked");
        check(!AlphaModernParityContract.claimHardwarePixelShift(false), "unverified pixel-shift blocked");
        check(AlphaModernParityContract.preCaptureBufferWithinCap(4, 8, 4_000_000L, 16_000_000L), "pre-capture fits");
        check(!AlphaModernParityContract.preCaptureBufferWithinCap(10, 8, 4_000_000L, 16_000_000L), "pre-capture overflow");
        check(AlphaModernParityContract.subjectRecognitionTrusted(0.85, 0.7), "trusted ROI accepted");
        check(!AlphaModernParityContract.subjectRecognitionTrusted(0.4, 0.7), "low-conf ROI rejected");
        check(AlphaModernParityContract.flickerDetected(100.0, 125.0, 0.10), "flicker flagged");
        check(!AlphaModernParityContract.flickerDetected(100.0, 102.0, 0.10), "steady light ok");
        check(AlphaModernParityContract.zebraTriggered(16300, 16000), "zebra triggered");
        check(AlphaModernParityContract.workingSetFits(8_000_000L, 64_000_000L, 0.5), "strip fits heap budget");
        check(AlphaModernParityContract.nativeParityOk(1000, 1000, 0), "exact native parity");
        check(!AlphaModernParityContract.nativeParityOk(1000, 1005, 1), "parity mismatch caught");
        check(AlphaModernParityContract.jobCleanlyFinalized(true, true), "clean finalize");
        check(!AlphaModernParityContract.jobCleanlyFinalized(true, false), "unrestored settings flagged");
        check(AlphaModernParityContract.thermalAndLatencyOk(42, 55, 80L, 200L), "thermal/latency ok");
        check(!AlphaModernParityContract.thermalAndLatencyOk(60, 55, 80L, 200L), "over-temp blocked");

        System.out.println("AlphaM081M100Test passed");
    }
}
