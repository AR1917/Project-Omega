package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.file.Files;

/** Host contract tests for M001 (AlphaReferenceSelector) and M002 (AlphaBurstScheduler). */
public final class AlphaM001M002Test {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    private static int[] makeGrid(int grid, int baseValue, int stripeAmp, boolean verticalOnly) {
        int side = AlphaReferenceSelector.SIDE;
        int tile = AlphaReferenceSelector.TILE;
        int[] data = new int[grid * grid * tile];
        for (int t = 0; t < grid * grid; t++) {
            for (int r = 0; r < side; r++) {
                for (int c = 0; c < side; c++) {
                    int delta = verticalOnly ? (r % 2 == 0 ? stripeAmp : -stripeAmp)
                            : (((r + c) % 2 == 0) ? stripeAmp : -stripeAmp);
                    int v = baseValue + delta;
                    if (v < 0) v = 0;
                    if (v > 1024) v = 1024;
                    data[t * tile + r * side + c] = v;
                }
            }
        }
        return data;
    }

    public static void main(String[] args) throws Exception {
        int grid = 5;
        int[] sharp = makeGrid(grid, 400, 120, false);
        int[] soft = makeGrid(grid, 400, 70, false);
        int[] shake = makeGrid(grid, 400, 120, true);
        int[] clipped = makeGrid(grid, 1020, 4, false);
        int[] occluded = makeGrid(grid, 400, 80, false);
        for (int i = 0; i < (grid * grid * 3 / 4) * AlphaReferenceSelector.TILE; i++) {
            occluded[i] = 0;
        }

        // OMG-HH-0001: Noise-normalized sharpness
        double sLowNoise = AlphaReferenceSelector.noiseNormalizedSharpness(sharp, 2.0);
        double sHighNoise = AlphaReferenceSelector.noiseNormalizedSharpness(sharp, 10.0);
        check(sLowNoise > sHighNoise * 4.0, "higher noise sigma lowers normalized sharpness");

        // OMG-HH-0002: Multi-frequency contrast
        check(AlphaReferenceSelector.multiFreqTileScore(sharp, 0, 1000)
                > AlphaReferenceSelector.multiFreqTileScore(soft, 0, 1000),
                "sharp tile outranks soft tile");
        check(AlphaReferenceSelector.multiFreqTileScore(clipped, 0, 1000) == 0.0,
                "saturated tile excluded from contrast score");

        // OMG-HH-0003: Directional shake vs isotropic defocus
        check(AlphaReferenceSelector.orientationAnisotropy(shake, 1000) > 10.0,
                "vertical-only stripes flagged as high anisotropy");
        check(Math.abs(AlphaReferenceSelector.orientationAnisotropy(sharp, 1000) - 1.0) < 0.05,
                "isotropic pattern has anisotropy near 1.0");

        // OMG-HH-0004 & 0005 & 0007: Saturation, occlusion, border retention
        check(AlphaReferenceSelector.saturatedFraction(clipped, 1000) > 0.9, "clipped fraction detected");
        check(AlphaReferenceSelector.usableCoverage(occluded, 1000) < 0.35, "occlusion coverage low");
        check(AlphaReferenceSelector.borderRetention(sharp, grid, 1000) == 1.0, "clean border retained");

        // OMG-HH-0006: ROI weighting
        check(AlphaReferenceSelector.roiWeight(12, grid, 2, 2) > AlphaReferenceSelector.roiWeight(0, grid, 2, 2),
                "subject ROI tile weighted above corner");

        // OMG-HH-0008..0010: Selection, duplicate rejection, manual override
        AlphaReferenceSelector.Candidate[] cands = new AlphaReferenceSelector.Candidate[] {
            new AlphaReferenceSelector.Candidate(0, 1, "h0", sharp, 2.0, 1.0, 0.0),
            new AlphaReferenceSelector.Candidate(1, 2, "h0", sharp, 2.0, 1.0, 0.0), // dup hash
            new AlphaReferenceSelector.Candidate(2, 1, "h2", sharp, 2.0, 1.0, 0.0), // dup seq
            new AlphaReferenceSelector.Candidate(3, 3, "h3", soft, 2.0, 1.0, 0.0),
            new AlphaReferenceSelector.Candidate(4, 4, "h4", clipped, 2.0, 1.0, 0.0),
            new AlphaReferenceSelector.Candidate(5, 5, "h5", occluded, 2.0, 1.0, 0.0),
            new AlphaReferenceSelector.Candidate(6, 6, "h6", shake, 2.0, 0.8, 0.0)
        };
        AlphaReferenceSelector.SelectionResult sel = AlphaReferenceSelector.select(cands, AlphaReferenceSelector.Config.defaults());
        check(sel.chosenIndex == 0 && !sel.manualOverrideApplied, "best unoccluded sharp frame wins");
        int dupRejected = 0;
        for (AlphaReferenceSelector.RankedAnchor a : sel.ranked) {
            if ("duplicate_hash".equals(a.reason) || "duplicate_sequence".equals(a.reason)) dupRejected++;
        }
        check(dupRejected == 2, "duplicate hash and sequence rejected");

        AlphaReferenceSelector.Config overrideCfg = new AlphaReferenceSelector.Config(
                grid, 2, 2, 1000, 2.2, 0.50, 0.35, 3);
        AlphaReferenceSelector.SelectionResult ov = AlphaReferenceSelector.select(cands, overrideCfg);
        check(ov.chosenIndex == 3 && ov.manualOverrideApplied, "valid manual override honored");

        // OMG-HH-0011..0020: AlphaBurstScheduler
        check(AlphaBurstScheduler.isSupportedProfile(3) && AlphaBurstScheduler.isSupportedProfile(32)
                && !AlphaBurstScheduler.isSupportedProfile(7), "supported burst profiles validated");
        check(AlphaBurstScheduler.admissibleCount(32, 8, 512L * 1024L * 1024L, 24L * 1024L * 1024L, 7400) == 8,
                "clamped to API max 8");
        check(AlphaBurstScheduler.admissibleCount(16, 16, 512L * 1024L * 1024L, 24L * 1024L * 1024L, 6200) == 3,
                "low battery clamps burst to safe minimum");
        check(AlphaBurstScheduler.shouldStopForPlateau(100.0, 100.5, 0.015), "plateau triggers stop");
        check(!AlphaBurstScheduler.shouldStopForPlateau(100.0, 110.0, 0.015), "meaningful gain continues");
        check(AlphaBurstScheduler.cadenceOk(1500L, 4000L) && !AlphaBurstScheduler.cadenceOk(5000L, 4000L),
                "cadence check works");
        check(!AlphaBurstScheduler.budgetExceeded(1000L, 5000L, 15000L)
                && AlphaBurstScheduler.budgetExceeded(1000L, 16000L, 15000L), "time budget enforced");
        check(AlphaBurstScheduler.recommendedShutterSec(1.0 / 60.0, 100.0, 50.0, 1.0 / 4000.0) <= 0.0051,
                "shutter adapts to motion");
        check(!AlphaBurstScheduler.hasCaptureGap(1000L, 1500L, 1000L)
                && AlphaBurstScheduler.hasCaptureGap(1000L, 2500L, 1000L)
                && AlphaBurstScheduler.hasCaptureGap(2000L, 1500L, 1000L), "monotonic gap detection works");
        check(AlphaBurstScheduler.canRetryShot(0, 2, 1000L, 15000L, 10.0, 50.0)
                && !AlphaBurstScheduler.canRetryShot(2, 2, 1000L, 15000L, 10.0, 50.0)
                && !AlphaBurstScheduler.canRetryShot(0, 2, 15000L, 15000L, 10.0, 50.0), "retry gating works");

        // Manifest atomic commit
        AlphaBurstScheduler.Manifest manifest = new AlphaBurstScheduler.Manifest();
        AlphaBurstScheduler.Readback rb = new AlphaBurstScheduler.Readback("100", 560, 1.0 / 250.0, 50.0f, 120, 1000L);
        check(rb.matches(new AlphaBurstScheduler.Readback("100", 560, 1.0 / 250.0, 50.0f, 120, 1500L), 0.001),
                "matching readbacks accepted");
        manifest.recordConfirmedClose(1, "DSC00001.ARW", "abc123", 1200L, rb);
        boolean rejectedOrder = false;
        try {
            manifest.recordConfirmedClose(1, "DSC00002.ARW", "def456", 1400L, rb);
        } catch (IllegalArgumentException expected) {
            rejectedOrder = true;
        }
        check(rejectedOrder, "non-increasing sequenceIndex rejected");

        File tmpDir = Files.createTempDirectory("alpha_m002_test").toFile();
        try {
            File out = new File(tmpDir, "burst_manifest.json");
            manifest.commitAtomic(out, 0L);
            check(out.exists() && out.length() > 20, "atomic manifest commit succeeded");
        } finally {
            File[] children = tmpDir.listFiles();
            if (children != null) {
                for (File f : children) f.delete();
            }
            tmpDir.delete();
        }

        System.out.println("AlphaM001M002Test passed");
    }
}
