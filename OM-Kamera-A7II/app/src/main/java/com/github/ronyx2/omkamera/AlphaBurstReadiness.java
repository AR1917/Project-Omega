package com.github.ronyx2.omkamera;

/**
 * Evaluates burst capture readiness from SD free space, battery mV, and estimated frame size (#33).
 * Host-testable with zero Android dependencies.
 */
public final class AlphaBurstReadiness {
    public static final int DEFAULT_MIN_BATTERY_MV = 6600;
    public static final long DEFAULT_SAFETY_MARGIN_BYTES = 64L * 1024L * 1024L;

    public static final class Status {
        public final boolean ready;
        public final int estimatedFramesAvailable;
        public final String reason;

        Status(boolean ready, int estimatedFramesAvailable, String reason) {
            this.ready = ready;
            this.estimatedFramesAvailable = estimatedFramesAvailable;
            this.reason = reason;
        }
    }

    private AlphaBurstReadiness() {
    }

    public static Status evaluate(long freeBytes, int batteryMv, long bytesPerFrame, int requestedFrames) {
        return evaluate(freeBytes, batteryMv, bytesPerFrame, requestedFrames, 0, Integer.MAX_VALUE);
    }

    public static Status evaluate(long freeBytes, int batteryMv, long bytesPerFrame, int requestedFrames,
                                  int thermalCelsius, int maxThermalCelsius) {
        if (freeBytes < 0L || batteryMv < 0 || bytesPerFrame <= 0L || requestedFrames <= 0) {
            return new Status(false, 0, "invalid_request");
        }
        long usable = Math.max(0L, freeBytes - DEFAULT_SAFETY_MARGIN_BYTES);
        int capacity = (int) Math.min(Integer.MAX_VALUE, usable / bytesPerFrame);
        if (thermalCelsius > maxThermalCelsius) {
            return new Status(false, capacity, "thermal_limit");
        }
        if (batteryMv > 0 && batteryMv < DEFAULT_MIN_BATTERY_MV) {
            return new Status(false, capacity, "low_battery");
        }
        if (capacity < requestedFrames) {
            return new Status(false, capacity, "insufficient_storage");
        }
        return new Status(true, capacity, "ok");
    }
}
