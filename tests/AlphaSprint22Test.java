package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Collections;

public final class AlphaSprint22Test {
    private static final int W = 192, H = 131, ONE = AlphaExposureMatch.ONE;

    private static void check(boolean ok, String failure) {
        if (!ok) throw new AssertionError(failure);
    }

    private static void estimator() {
        int n = 25 * 36;
        int[] black = {100, 280, 500, 620};
        int[] source = new int[4 * n], sample = new int[4 * n];
        for (int mode = 0; mode < 10; mode++) {
            for (int i = 0; i < n; i++) {
                for (int p = 0; p < 4; p++) {
                    int value = 500 + 100 * ((i * 7 + p) % 95);
                    if (mode == 5) value = 3000;
                    if (mode == 6) value = 15900;
                    if (mode == 7) value = 10;
                    source[i * 4 + p] = black[p] + value;
                    double factor = 1.04;
                    if (mode == 1) factor = .95;
                    if (mode == 2) factor = 1.30;
                    if (mode == 3 && p == 3) factor = 1.01;
                    if (mode == 8 && i < 17 * 36) factor = 1;
                    if (mode == 9) factor = 1.001;
                    sample[i * 4 + p] = black[p] + (mode == 4 ? value + 120 : (int) Math.round(value * factor));
                }
            }
            int gain = AlphaExposureMatch.estimate(source, sample, n, black, 16383);
            if (mode < 2) {
                check(Math.abs((double) gain / ONE - 1 / (mode == 0 ? 1.04 : .95)) < .0001, "wrong gain");
                for (int i = 0; i < sample.length; i++) {
                    int corrected = AlphaExposureMatch.apply(sample[i], black[i % 4], gain);
                    check(Math.abs(corrected - source[i]) <= 1, "black subtraction or phase");
                }
            } else check(gain == ONE, "unsafe correction in mode " + mode);
        }
        check(AlphaExposureMatch.apply(65535, 0, 17694) > 65535, "overflow before clipping check");
        check(AlphaExposureMatch.apply(0, 620, 17694) == 0, "negative underflow");
    }

    private static int signal(int x, int y) {
        return 1600 + 1300 * ((x / 4 + 2 * (y / 6)) % 5) + 100 * (x & 1) + 200 * (y & 1);
    }

    private static File write(Path root, String name, double scale, int... edits) throws Exception {
        byte[] data = Arrays.copyOf(AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000), 256 + 2 * W * H);
        ByteBuffer b = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(74, W);
        b.putInt(86, H);
        b.putInt(134, 2 * W * H);
        b.position(256);
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) b.putShort((short) (512 + Math.round(scale * signal(x, y))));
        }
        for (int i = 0; i < edits.length; i += 3) {
            b.putShort(256 + 2 * (edits[i + 1] * W + edits[i]), (short) edits[i + 2]);
        }
        return AlphaSprint8Test.write(root, name + ".ARW", data);
    }

    private static final class Merge {
        final int[][] pixels = new int[H][W];
        final AlphaMergeReport.Result report;
        final File selected;
        Merge(File... input) throws Exception {
            RawTools.Rows rows = RawTools.combine(Arrays.asList(input), RawTools.Mode.MEAN);
            try {
                check(rows.frameCount() == input.length, "unexpected rejected frame");
                selected = rows.meta().file;
                rows.trackMerge();
                for (int y = 0; y < H; y++) {
                    rows.row(y, pixels[y]);
                    if (y == 32) rows.row(y, pixels[y]);
                }
                report = rows.mergeResult();
                check(report != null && report.referencePixels + report.mergedPixels == W * H, "incomplete report");
            } finally {
                rows.close();
            }
        }
    }

    private static void integration(Path root) throws Exception {
        File a = write(root, "anchor", 1);
        File b = write(root, "second", 1);
        File brighter = write(root, "brighter", 1.04, 8, 32, 16383);
        File matched = write(root, "dimmer", .95);
        Merge balanced = new Merge(a, b, brighter, matched);
        check(balanced.selected.equals(a), "agreement reference lost");
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) {
                check(Math.abs(balanced.pixels[y][x] - 512 - signal(x, y)) <= 1, "brightness or clipping leak");
            }
        }
        check(balanced.report.minFrames[5] == 3, "saturated observation must be omitted");
        File dng = root.resolve("gain.dng").toFile();
        balanced.report.save(dng, a.getName(), 4, 4, Collections.<String[]>emptyList());
        String tsv = new String(Files.readAllBytes(root.resolve("gain.dng.merge.tsv")), StandardCharsets.UTF_8);
        check(tsv.contains("exposure_matched_frames\t2\n") && tsv.contains("exposure_gain\tbrighter.ARW\t0.")
                && tsv.contains("exposure_gain\tdimmer.ARW\t1."), "direction or identity of per-frame gains");

        // x=8 is outside the sparse screen. Test both sides of a 32-row decode boundary.
        File hot = write(root, "hot", 1, 8, 32, 15000, 9, 63, 0);
        Merge repaired = new Merge(hot, a, b);
        check(repaired.selected.equals(hot), "reference impulse fixture");
        check(repaired.report.repairedReferencePixels == 2 && repaired.report.excludedImpulseSamples == 0
                && repaired.report.referencePixels == 0 && repaired.report.featheredPixels == 0,
                "unanimous same-phase repair, halo, or duplicate-row accounting");
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) check(repaired.pixels[y][x] == 512 + signal(x, y), "unrelated pixel changed");
        }
        check(Math.abs(repaired.report.meanEffectiveFrames - (3 - 2.0 / (W * H))) < 1e-8, "repair weight count");
        Merge candidate = new Merge(a, hot, b);
        check(candidate.report.repairedReferencePixels == 0 && candidate.report.excludedImpulseSamples == 2
                && candidate.report.featheredPixels == 0 && candidate.pixels[32][8] == 512 + signal(8, 32),
                "a single bad sample should leave all neighbors usable");
        Merge pair = new Merge(hot, b);
        check(pair.pixels[32][8] == 15000 && pair.report.repairedReferencePixels == 0, "only one alternate");
        File different = write(root, "different", 1, 8, 32, 512 + signal(8, 32) + 220);
        Merge split = new Merge(hot, a, different);
        check(split.pixels[32][8] == 15000, "disputed observation changed");
        File cluster = write(root, "cluster", 1, 8, 32, 15000, 9, 32, 14900);
        Merge motion = new Merge(cluster, a, b);
        check(motion.pixels[32][8] == 15000 && motion.pixels[32][9] == 14900
                && motion.report.repairedReferencePixels == 0, "multi-pixel motion mistaken for a defect");
        File margin = write(root, "margin", 1, 0, 31, 15000);
        check(new Merge(margin, a, b).pixels[31][0] == 15000, "missing spatial support at edge");
        File identical = write(root, "persistent", 1, 8, 32, 15000, 9, 63, 0);
        check(new Merge(hot, identical, a).pixels[32][8] == 15000, "persistent point should survive");
    }

    public static void main(String[] args) throws Exception {
        estimator();
        Path root = Files.createTempDirectory("alpha-s22");
        RawFile.useNative = false;
        try {
            integration(root);
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
        System.out.println("Sprint 22 exposure, highlights, spatial support, impulse consensus and persistence passed");
    }
}
