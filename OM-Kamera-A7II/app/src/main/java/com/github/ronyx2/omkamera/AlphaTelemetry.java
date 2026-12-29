package com.github.ronyx2.omkamera;

/**
 * Lightweight runtime telemetry snapshot for diagnostics (#59).
 * Reports JVM heap usage, dropped wheel ticks, API rejections, and schema version.
 */
public final class AlphaTelemetry {
    private AlphaTelemetry() {
    }

    public static String snapshotJson(AlphaWheelGuard wheelGuard, AlphaApiGuard apiGuard, AlphaRingLog ringLog) {
        return snapshotJson(wheelGuard, apiGuard, ringLog, -1, Integer.MIN_VALUE);
    }

    public static String snapshotJson(AlphaWheelGuard wheelGuard, AlphaApiGuard apiGuard, AlphaRingLog ringLog,
                                      int batteryMv, int thermalCelsius) {
        Runtime rt = Runtime.getRuntime();
        long free = rt.freeMemory();
        long total = rt.totalMemory();
        long used = Math.max(0L, total - free);
        long max = rt.maxMemory();
        long dropped = wheelGuard == null ? 0L : wheelGuard.droppedCount();
        long rejected = apiGuard == null ? 0L : apiGuard.rejectedCount();
        int logs = ringLog == null ? 0 : ringLog.size();
        StringBuilder sb = new StringBuilder();
        sb.append("{\"schema\":").append(AlphaApiGuard.SCHEMA_VERSION)
                .append(",\"heap_used_bytes\":").append(used)
                .append(",\"heap_total_bytes\":").append(total)
                .append(",\"heap_max_bytes\":").append(max)
                .append(",\"wheel_dropped\":").append(dropped)
                .append(",\"api_rejected\":").append(rejected)
                .append(",\"ring_log_entries\":").append(logs);
        if (batteryMv >= 0) {
            sb.append(",\"battery_mv\":").append(batteryMv);
        }
        if (thermalCelsius != Integer.MIN_VALUE) {
            sb.append(",\"thermal_celsius\":").append(thermalCelsius);
        }
        sb.append("}");
        return sb.toString();
    }
}
