package com.github.ronyx2.omkamera;

/**
 * Lightweight runtime telemetry snapshot for diagnostics (#59).
 * Reports JVM heap usage, dropped wheel ticks, API rejections, and schema version.
 */
public final class AlphaTelemetry {
    private AlphaTelemetry() {
    }

    public static String snapshotJson(AlphaWheelGuard wheelGuard, AlphaApiGuard apiGuard, AlphaRingLog ringLog) {
        Runtime rt = Runtime.getRuntime();
        long free = rt.freeMemory();
        long total = rt.totalMemory();
        long used = Math.max(0L, total - free);
        long max = rt.maxMemory();
        long dropped = wheelGuard == null ? 0L : wheelGuard.droppedCount();
        long rejected = apiGuard == null ? 0L : apiGuard.rejectedCount();
        int logs = ringLog == null ? 0 : ringLog.size();
        return "{\"schema\":" + AlphaApiGuard.SCHEMA_VERSION
                + ",\"heap_used_bytes\":" + used
                + ",\"heap_total_bytes\":" + total
                + ",\"heap_max_bytes\":" + max
                + ",\"wheel_dropped\":" + dropped
                + ",\"api_rejected\":" + rejected
                + ",\"ring_log_entries\":" + logs
                + "}";
    }
}
