package com.github.ronyx2.omkamera;

import java.util.Collections;
import java.util.List;

public final class AlphaCameraHardeningTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        // 1. AlphaBurstReadiness thermal gating and negative-input rejection
        AlphaBurstReadiness.Status bad = AlphaBurstReadiness.evaluate(-1L, 7000, 1024L, 2);
        check(!bad.ready && "invalid_request".equals(bad.reason), "negative freeBytes rejected");
        AlphaBurstReadiness.Status hot = AlphaBurstReadiness.evaluate(512L * 1024L * 1024L, 7400, 24L * 1024L * 1024L, 5, 62, 55);
        check(!hot.ready && "thermal_limit".equals(hot.reason), "thermal limit blocks burst");
        AlphaBurstReadiness.Status ok = AlphaBurstReadiness.evaluate(512L * 1024L * 1024L, 7400, 24L * 1024L * 1024L, 5, 42, 55);
        check(ok.ready && "ok".equals(ok.reason), "cool/charged/ample storage burst ready");

        // 2. AlphaRingLog CRLF sanitization, secret redaction, and clear()
        AlphaRingLog log = new AlphaRingLog(4);
        log.record(100L, "net\r\n", "connecting token=secret123 password=hunter2\nnext");
        List<String> snap = log.snapshot();
        check(snap.size() == 1, "ring log recorded one entry");
        String entry = snap.get(0);
        check(!entry.contains("\r") && !entry.contains("\n"), "CRLF stripped from ring log");
        check(!entry.contains("secret123") && !entry.contains("hunter2"), "credentials redacted");
        check(entry.contains("token=[REDACTED]") && entry.contains("password=[REDACTED]"), "redaction markers present");
        log.clear();
        check(log.size() == 0 && log.snapshot().isEmpty(), "clear empties ring log");

        // 3. AlphaRecipeStore null map and >64 KiB payload rejection
        check("".equals(AlphaRecipeStore.toYaml(null)), "null recipe serializes to empty");
        check(AlphaRecipeStore.parseYaml(null).isEmpty(), "null YAML parses to empty");
        StringBuilder huge = new StringBuilder();
        for (int i = 0; i < AlphaRecipeStore.MAX_YAML_CHARS + 10; i++) {
            huge.append('a');
        }
        boolean rejectedHuge = false;
        try {
            AlphaRecipeStore.parseYaml(huge.toString());
        } catch (IllegalArgumentException expected) {
            rejectedHuge = true;
        }
        check(rejectedHuge, "oversized recipe YAML rejected");

        // 4. AlphaTelemetry battery and thermal JSON fields
        String tel = AlphaTelemetry.snapshotJson(null, null, log, 7350, 41);
        check(tel.contains("\"battery_mv\":7350") && tel.contains("\"thermal_celsius\":41"),
                "telemetry includes battery and thermal readings");

        // 5. AlphaMergeWeights bounds validation
        boolean rejectedGrid = false;
        try {
            AlphaMergeWeights.vertical(new boolean[4], -1, 2, 0, 2);
        } catch (IllegalArgumentException expected) {
            rejectedGrid = true;
        }
        check(rejectedGrid, "AlphaMergeWeights rejects invalid cell index");

        // 6. AlphaErrorCatalog recovery mapping
        check("check_sd_card_and_retry".equals(AlphaErrorCatalog.recoveryAction(AlphaErrorCatalog.HASH_FAILED)),
                "hash failure maps to SD retry");
        check("abort_and_restore_settings".equals(AlphaErrorCatalog.recoveryAction("unknown")),
                "unknown error maps to safe abort and restore");

        // 7. AlphaShutterGate and AlphaTimerGate generation isolation
        AlphaShutterGate shutter = new AlphaShutterGate();
        shutter.arm();
        long tok1 = shutter.receipt();
        shutter.clear();
        shutter.arm();
        long tok2 = shutter.receipt();
        check(!shutter.accepts(tok1) && shutter.accepts(tok2), "stale shutter token rejected");

        AlphaTimerGate timer = new AlphaTimerGate();
        long t1 = timer.start();
        long t2 = timer.start();
        check(!timer.consume(t1) && timer.consume(t2) && !timer.consume(t2),
                "timer token is single-use and superseded on restart");

        System.out.println("AlphaCameraHardeningTest passed");
    }
}
