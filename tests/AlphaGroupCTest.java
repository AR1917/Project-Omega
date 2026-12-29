package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileOutputStream;
import java.util.List;

public final class AlphaGroupCTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) throws Exception {
        // #30 per-channel wheel intervals
        AlphaWheelGuard wg = new AlphaWheelGuard(20L, 40L, 200L);
        wg.setChannelIntervals(2, 100L, 150L);
        check(wg.shouldDispatch(2, 1, 1000L, 1000L), "ch2 first tick accepted");
        check(!wg.shouldDispatch(2, 1, 1050L, 1050L), "ch2 uses overridden min interval");
        check(wg.shouldDispatch(2, 1, 1110L, 1110L), "ch2 tick after override passes");

        // #32 focus-step calibration per lens
        AlphaFocusStepCalibration cal = new AlphaFocusStepCalibration();
        check(cal.get("unknown").focusStepSize == 3, "fallback profile returned");
        cal.put(new AlphaFocusStepCalibration.Profile("FE55F18", 2, 180));
        check(cal.get("FE55F18").settleDelayMs == 180, "saved lens profile retrieved");

        // #33 burst readiness
        AlphaBurstReadiness.Status ok = AlphaBurstReadiness.evaluate(512L * 1024L * 1024L, 7400, 25L * 1024L * 1024L, 8);
        check(ok.ready && ok.estimatedFramesAvailable >= 8, "burst ready when storage & battery ok");
        AlphaBurstReadiness.Status lowBat = AlphaBurstReadiness.evaluate(512L * 1024L * 1024L, 6200, 25L * 1024L * 1024L, 2);
        check(!lowBat.ready && "low_battery".equals(lowBat.reason), "low battery rejected");

        // #35 ring log
        AlphaRingLog log = new AlphaRingLog(3);
        log.record(10L, "t1", "a");
        log.record(20L, "t2", "b");
        log.record(30L, "t3", "c");
        log.record(40L, "t4", "d");
        List<String> snap = log.snapshot();
        check(snap.size() == 3 && snap.get(0).contains("t2") && snap.get(2).contains("t4"), "ring overwrites oldest");

        // #27 sha256 + #28 embedded JPEG extraction
        File tmp = File.createTempFile("omega_groupc_", ".arw");
        try {
            byte[] payload = new byte[] {
                0x00, 0x01, 0x02,
                (byte) 0xff, (byte) 0xd8, (byte) 0xff, (byte) 0xe0, 0x11, 0x22, (byte) 0xff, (byte) 0xd9,
                0x03, 0x04
            };
            try (FileOutputStream out = new FileOutputStream(tmp)) {
                out.write(payload);
            }
            String sha = AlphaMediaIndex.sha256Hex(tmp);
            check(sha != null && sha.length() == 64, "sha256 returns 64 hex chars");
            byte[] thumb = AlphaMediaIndex.extractEmbeddedJpeg(tmp, 1024);
            check(thumb != null && thumb.length == 8, "embedded jpeg extracted cleanly");
            check((thumb[0] & 0xff) == 0xff && (thumb[1] & 0xff) == 0xd8, "thumb starts with SOI");
        } finally {
            tmp.delete();
        }

        System.out.println("AlphaGroupCTest passed");
    }
}
