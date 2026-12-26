package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Collections;

public final class AlphaBenefitTest {
    private static void expect(AlphaMergeReport.Result result, double effective, double variance) {
        if (result == null || !(Math.abs(result.meanEffectiveFrames - effective) < 1e-12)
                || !(Math.abs(result.predictedNoiseRmsRatio - Math.sqrt(variance)) < 1e-12)) {
            throw new AssertionError("Incorrect weighted frame count or noise prediction");
        }
    }

    private static void mixedWeights() {
        AlphaMergeReport report = new AlphaMergeReport(6, 2);
        int[] raw = new int[6];
        byte[] counts = {3, 3, 3, 24, 24, 3};
        byte[] totals = {12, 8, 8, 96, 50, 12};
        for (int y = 0; y < 2; y++) {
            report.beginBand(6);
            // Equal totals and contributor counts can have different sums of squares.
            report.recordWeight(1, 1);
            report.recordWeight(1, 3);
            report.recordWeight(2, 2);
            report.recordWeight(2, 2);
            for (int frame = 1; frame < 24; frame++) report.recordWeight(4, 2);
            report.row(y, raw, raw, counts, totals, 0, 1, 5);
            report.row(y, raw, raw, counts, totals, 0, 1, 5);
        }
        // Two reference margins plus [4,1,3], [4,2,2], 24 full frames and [4,2,...,2].
        expect(report.complete(), (2 + 64.0 / 26 + 64.0 / 24 + 24 + 2500.0 / 108) / 6,
                (2 + 26.0 / 64 + 24.0 / 64 + 1.0 / 24 + 108.0 / 2500) / 6);
    }

    private static byte[] frame(boolean motion) {
        byte[] data = Arrays.copyOf(AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000), 256 + 20000);
        ByteBuffer bytes = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        bytes.putInt(66 + 8, 100);
        bytes.putInt(66 + 12 + 8, 100);
        bytes.putInt(66 + 5 * 12 + 8, 20000);
        bytes.position(256);
        for (int y = 0; y < 100; y++) {
            for (int x = 0; x < 100; x++) {
                int checker = (x / 4 + y / 4) % 2;
                bytes.putShort((short) (2000 + checker * 2600 + (motion && x < 4 && y < 4 ? 1800 : 0)));
            }
        }
        return data;
    }

    private static void integration(Path root) throws Exception {
        RawFile.useNative = false;
        File first = AlphaSprint8Test.write(root, "a.ARW", frame(false));
        File second = AlphaSprint8Test.write(root, "b.ARW", frame(true));
        RawTools.Rows rows = RawTools.combine(Arrays.asList(first, second), RawTools.Mode.MEAN);
        try {
            int[] out = new int[100];
            rows.row(0, out); // Tracking can start after the first decode.
            rows.trackMerge();
            for (int y = 0; y < 100; y++) rows.row(y, out);
            AlphaMergeReport.Result report = rows.mergeResult();
            // A 16x4 rejection in the top left. Each ramp weight covers 16x2 + 2x4 pixels.
            if (report.referencePixels != 64 || report.featheredPixels != 120) {
                throw new AssertionError("Unexpected corner weights");
            }
            double effective = 64 + 9816 * 2, variance = 64 + 9816 * 0.5;
            for (int w = 1; w < 4; w++) {
                double n = (4.0 + w) * (4.0 + w) / (16 + w * w);
                effective += 40 * n;
                variance += 40 / n;
            }
            expect(report, effective / 10000, variance / 10000);
            report.save(root.resolve("merged.dng").toFile(), "a.ARW", 2, 2, Collections.<String[]>emptyList());
            String tsv = new String(Files.readAllBytes(root.resolve("merged.dng.merge.tsv")), StandardCharsets.UTF_8);
            if (!tsv.startsWith("alpha_raw_mean_report\t3\n")
                    || !tsv.contains("noise_model\tindependent_equal_variance_after_matching_fixed_weights\n")
                    || !tsv.contains("mean_effective_frames\t" + report.meanEffectiveFrames + "\n")
                    || !tsv.contains("predicted_noise_rms_ratio\t" + report.predictedNoiseRmsRatio + "\n")) {
                throw new AssertionError("Missing weighted noise estimates or model");
            }
        } finally {
            rows.close();
        }
    }

    public static void main(String[] args) throws Exception {
        expect(AlphaMergeReport.uniform(5, 5, 1), 1, 1);
        expect(AlphaMergeReport.uniform(6024, 4024, 4096), 4096, 1.0 / 4096);
        AlphaMergeReport.Result four = AlphaMergeReport.uniform(100, 100, 4);
        if (!four.benefitLabel(true).contains("50% of single") || !four.benefitLabel(false).contains("50% vom Einzelbild")
                || !AlphaMergeReport.uniform(1, 1, 1).benefitLabel(true).contains("100% of single")) {
            throw new AssertionError("Display the modeled residual noise fraction, not the reduction");
        }
        mixedWeights();
        Path root = Files.createTempDirectory("alpha-benefit");
        try {
            integration(root);
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
        System.out.println("RAW Mean effective frame counts, predicted RMS noise and model reporting passed");
    }
}
