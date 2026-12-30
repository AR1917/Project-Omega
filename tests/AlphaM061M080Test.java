package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaWorkspaceContract (M064/M076-M080). */
public final class AlphaM061M080Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaWorkspaceContract.mosaicOverlapSufficient(0.30, 0.20), "overlap sufficient");
        check(!AlphaWorkspaceContract.mosaicOverlapSufficient(0.05, 0.20), "overlap insufficient");

        String validHash = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        check(AlphaWorkspaceContract.masterOutputValid(1024L, validHash), "valid master output accepted");
        check(!AlphaWorkspaceContract.masterOutputValid(0L, validHash), "0-byte master rejected");
        check(!AlphaWorkspaceContract.masterOutputValid(1024L, "badhash"), "short hash rejected");

        check(AlphaWorkspaceContract.sameBurstWindow(1000L, 2500L, 2000L), "within burst window");
        check(!AlphaWorkspaceContract.sameBurstWindow(1000L, 5000L, 2000L), "outside burst window");

        check(AlphaWorkspaceContract.loupeCropInBounds(6000, 4000, 100, 200, 512), "loupe crop in bounds");
        check(!AlphaWorkspaceContract.loupeCropInBounds(6000, 4000, 5800, 200, 512), "loupe crop out of bounds");

        check("highlight_clipped".equals(AlphaWorkspaceContract.qualityFeedbackReason(true, false, false)),
                "clip feedback");
        check("ok".equals(AlphaWorkspaceContract.qualityFeedbackReason(false, false, false)), "ok feedback");

        check(AlphaWorkspaceContract.compositeNrFrameCountValid(8, 8), "8-frame NR valid");
        check(!AlphaWorkspaceContract.compositeNrFrameCountValid(16, 8), "16-frame exceeds 8-frame backend");

        System.out.println("AlphaM061M080Test passed");
    }
}
