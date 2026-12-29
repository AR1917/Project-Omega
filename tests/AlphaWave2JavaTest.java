package com.github.ronyx2.omkamera;

public final class AlphaWave2JavaTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        // #55 constant-time token compare
        check(AlphaApiGuard.constantTimeEquals("secret123", "secret123"), "matching tokens pass");
        check(!AlphaApiGuard.constantTimeEquals("secret123", "secret124"), "differing tokens fail");
        check(!AlphaApiGuard.constantTimeEquals("short", "longer"), "different length tokens fail");
        check(!AlphaApiGuard.constantTimeEquals(null, "abc"), "null token fails safely");

        // #59 telemetry snapshot JSON
        AlphaWheelGuard wg = new AlphaWheelGuard(30L, 60L, 200L);
        wg.shouldDispatch(0, 1, 1000L, 1000L);
        wg.shouldDispatch(0, 1, 1010L, 1010L); // dropped
        AlphaApiGuard ag = new AlphaApiGuard(true, 1, 1000L);
        ag.allowRequest(100L, true); // rejected (read-only)
        AlphaRingLog rl = new AlphaRingLog(8);
        rl.record(50L, "sys", "boot");

        String json = AlphaTelemetry.snapshotJson(wg, ag, rl);
        check(json.contains("\"schema\":1"), "telemetry includes schema version");
        check(json.contains("\"wheel_dropped\":1"), "telemetry tracks dropped wheel ticks");
        check(json.contains("\"api_rejected\":1"), "telemetry tracks rejected API requests");
        check(json.contains("\"ring_log_entries\":1"), "telemetry tracks ring log count");

        System.out.println("AlphaWave2JavaTest passed");
    }
}
