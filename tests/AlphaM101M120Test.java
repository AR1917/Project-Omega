package com.github.ronyx2.omkamera;

/** Host contract tests for AlphaOmniViewContract (M112, M113, M118, M120). */
public final class AlphaM101M120Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        check(AlphaOmniViewContract.azimuthAddsCoverage(new double[] { 0.0, 90.0 }, 180.0, 30.0),
                "new azimuth adds coverage");
        check(!AlphaOmniViewContract.azimuthAddsCoverage(new double[] { 0.0, 90.0 }, 5.0, 30.0),
                "redundant azimuth rejected");
        check(!AlphaOmniViewContract.azimuthAddsCoverage(new double[] { 0.0 }, 355.0, 30.0),
                "wraparound redundant azimuth rejected");

        check(AlphaOmniViewContract.sameSessionId("sess-1", "sess-1"), "matching session IDs");
        check(!AlphaOmniViewContract.sameSessionId("sess-1", "sess-2"), "mismatched session IDs");
        check(!AlphaOmniViewContract.sameSessionId("", ""), "empty session IDs rejected");

        check(AlphaOmniViewContract.withinCameraExecutionBudget(4, 8, 1024L, 4096L), "within budget");
        check(!AlphaOmniViewContract.withinCameraExecutionBudget(12, 8, 1024L, 4096L), "view cap exceeded");

        check("reference_only".equals(AlphaOmniViewContract.dispatchOmniViewMode(true, false, true, true)),
                "invalid pose falls back to reference_only");
        check("multiview_surface_fusion".equals(AlphaOmniViewContract.dispatchOmniViewMode(false, true, true, true)),
                "no opt-in selects surface fusion not virtual view");
        check("virtual_view_experimental".equals(AlphaOmniViewContract.dispatchOmniViewMode(true, true, true, true)),
                "explicit opt-in selects experimental virtual view");
        check("reference_only".equals(AlphaOmniViewContract.dispatchOmniViewMode(true, true, false, true)),
                "dynamic scene falls back to reference_only");

        System.out.println("AlphaM101M120Test passed");
    }
}
