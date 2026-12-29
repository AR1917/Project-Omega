package com.github.ronyx2.omkamera;

public final class AlphaWheelGuardTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        AlphaWheelGuard guard = new AlphaWheelGuard(30L, 60L, 200L);

        // First event always passes
        check(guard.shouldDispatch(0, 1, 1000L, 1000L), "first tick accepted");
        // Rapid same-direction bounce dropped
        check(!guard.shouldDispatch(0, 1, 1015L, 1015L), "rapid same-dir tick dropped");
        // After min interval, same-direction passes
        check(guard.shouldDispatch(0, 1, 1035L, 1035L), "spaced same-dir tick accepted");
        // Rapid reversal bounce dropped
        check(!guard.shouldDispatch(0, -1, 1060L, 1060L), "rapid reversal dropped");
        // After reversal guard, reversal passes
        check(guard.shouldDispatch(0, -1, 1100L, 1100L), "spaced reversal accepted");
        // Stale queued backlog event dropped
        check(!guard.shouldDispatch(0, -1, 900L, 1200L), "stale backlog tick dropped");
        // Different channel is independent
        check(guard.shouldDispatch(1, 1, 1205L, 1205L), "other dial channel independent");
        // Non-dial key (direction 0) always passes
        check(guard.shouldDispatch(0, 0, 100L, 1210L), "non-dial passes");
        check(guard.droppedCount() == 3L, "dropped count matches");

        guard.reset();
        check(guard.droppedCount() == 0L, "reset clears count");
        check(guard.shouldDispatch(0, 1, 1220L, 1220L), "accepted after reset");

        System.out.println("AlphaWheelGuardTest passed");
    }
}
