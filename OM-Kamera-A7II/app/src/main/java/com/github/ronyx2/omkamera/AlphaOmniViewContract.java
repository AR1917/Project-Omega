package com.github.ronyx2.omkamera;

/**
 * Host-testable contracts for OmniView camera guidance, session grouping,
 * bounded execution, and conservative mode dispatch (M112, M113, M118, M120).
 * Zero Android dependencies.
 */
public final class AlphaOmniViewContract {
    private AlphaOmniViewContract() {
    }

    /** M112: Return true when a new azimuth angle adds meaningful angular spacing. */
    public static boolean azimuthAddsCoverage(double[] capturedAnglesDeg, double candidateDeg, double minSpacingDeg) {
        if (!Double.isFinite(candidateDeg) || !Double.isFinite(minSpacingDeg) || minSpacingDeg <= 0.0) {
            return false;
        }
        if (capturedAnglesDeg == null || capturedAnglesDeg.length == 0) {
            return true;
        }
        double cand = normalizeAngle(candidateDeg);
        for (double ang : capturedAnglesDeg) {
            if (!Double.isFinite(ang)) {
                continue;
            }
            double diff = Math.abs(cand - normalizeAngle(ang));
            double circ = Math.min(diff, 360.0 - diff);
            if (circ < minSpacingDeg) {
                return false;
            }
        }
        return true;
    }

    private static double normalizeAngle(double deg) {
        double r = deg % 360.0;
        return r < 0.0 ? r + 360.0 : r;
    }

    /** M113: Strict non-empty session identifier equality. */
    public static boolean sameSessionId(String sessionA, String sessionB) {
        if (sessionA == null || sessionB == null) {
            return false;
        }
        String a = sessionA.trim();
        String b = sessionB.trim();
        return !a.isEmpty() && a.equals(b);
    }

    /** M118: Enforce view-count and memory bounds before starting multi-view execution. */
    public static boolean withinCameraExecutionBudget(int viewCount, int maxViews,
                                                      long estimatedBytes, long maxBytes) {
        if (viewCount < 1 || maxViews < 1 || estimatedBytes < 0L || maxBytes <= 0L) {
            return false;
        }
        return viewCount <= maxViews && estimatedBytes <= maxBytes;
    }

    /** M120: Conservative OmniView mode dispatch requiring explicit opt-in for virtual views. */
    public static String dispatchOmniViewMode(boolean optInVirtualView, boolean poseValid,
                                              boolean staticScene, boolean experimentalAllowed) {
        if (!experimentalAllowed || !poseValid) {
            return "reference_only";
        }
        if (optInVirtualView && staticScene) {
            return "virtual_view_experimental";
        }
        if (staticScene) {
            return "multiview_surface_fusion";
        }
        return "reference_only";
    }
}
