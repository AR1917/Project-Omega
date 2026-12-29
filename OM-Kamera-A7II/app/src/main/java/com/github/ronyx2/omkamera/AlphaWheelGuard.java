package com.github.ronyx2.omkamera;

/**
 * Drops stale control-wheel / dial backlog events so menus stop scrolling
 * immediately when the physical wheel stops spinning on Sony Android 4.x hardware.
 *
 * Host-testable with zero Android dependencies.
 */
public final class AlphaWheelGuard {
    public static final long DEFAULT_MIN_INTERVAL_MS = 28L;
    public static final long DEFAULT_REVERSAL_GUARD_MS = 55L;
    public static final long DEFAULT_MAX_EVENT_AGE_MS = 220L;

    private final long minIntervalMs;
    private final long reversalGuardMs;
    private final long maxEventAgeMs;

    private int lastChannel = -1;
    private int lastDirection = 0;
    private long lastAcceptedMs = Long.MIN_VALUE;
    private long droppedCount = 0L;

    public AlphaWheelGuard() {
        this(DEFAULT_MIN_INTERVAL_MS, DEFAULT_REVERSAL_GUARD_MS, DEFAULT_MAX_EVENT_AGE_MS);
    }

    public AlphaWheelGuard(long minIntervalMs, long reversalGuardMs, long maxEventAgeMs) {
        if (minIntervalMs < 0L || reversalGuardMs < 0L || maxEventAgeMs < 0L) {
            throw new IllegalArgumentException("Guard intervals must be non-negative");
        }
        this.minIntervalMs = minIntervalMs;
        this.reversalGuardMs = reversalGuardMs;
        this.maxEventAgeMs = maxEventAgeMs;
    }

    /**
     * Decide whether a wheel/dial tick should be dispatched to the UI.
     *
     * @param channel   Logical dial/wheel channel id (non-negative).
     * @param direction +1 for clockwise, -1 for counterclockwise, 0 to ignore.
     * @param eventTimeMs Timestamp when the hardware event occurred (uptime ms).
     * @param nowMs     Current monotonic clock timestamp (uptime ms).
     * @return true if the event should be processed, false if dropped as stale or bounce.
     */
    public synchronized boolean shouldDispatch(int channel, int direction, long eventTimeMs, long nowMs) {
        if (direction == 0) {
            return true;
        }
        if (maxEventAgeMs > 0L && nowMs > eventTimeMs && (nowMs - eventTimeMs) > maxEventAgeMs) {
            droppedCount++;
            return false;
        }
        if (lastAcceptedMs != Long.MIN_VALUE && channel == lastChannel && nowMs >= lastAcceptedMs) {
            long dt = nowMs - lastAcceptedMs;
            if (direction == lastDirection && dt < minIntervalMs) {
                droppedCount++;
                return false;
            }
            if (direction != lastDirection && dt < reversalGuardMs) {
                droppedCount++;
                return false;
            }
        }
        lastChannel = channel;
        lastDirection = direction;
        lastAcceptedMs = nowMs;
        return true;
    }

    /** Returns how many wheel/dial events have been dropped since construction or reset. */
    public synchronized long droppedCount() {
        return droppedCount;
    }

    /** Clears debounce state (e.g. when changing screens or pausing the activity). */
    public synchronized void reset() {
        lastChannel = -1;
        lastDirection = 0;
        lastAcceptedMs = Long.MIN_VALUE;
        droppedCount = 0L;
    }
}
