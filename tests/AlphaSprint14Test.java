package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

public final class AlphaSprint14Test {
    private static final int SIZE = 100;

    private static byte[] frame(int offset, int shift, boolean soft, boolean localChange) {
        byte[] data = Arrays.copyOf(AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000),
                256 + SIZE * SIZE * 2);
        ByteBuffer bytes = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        bytes.putInt(66 + 8, SIZE);
        bytes.putInt(66 + 12 + 8, SIZE);
        bytes.putInt(66 + 5 * 12 + 8, SIZE * SIZE * 2);
        bytes.position(256);
        for (int y = 0; y < SIZE; y++) {
            for (int x = 0; x < SIZE; x++) {
                int texture = ((x + shift) / 4 + y / 4) % 2;
                boolean motionRow = (y >= 44 && y < 56) || (y >= 64 && y < 72);
                int motion = localChange && x >= 44 && x < 56 && motionRow ? 1800 : 0;
                bytes.putShort((short) (2000 + offset + motion + (soft ? 0 : 2600 * texture)));
            }
        }
        return data;
    }

    private static void expect(File first, File second, File reference, int value) throws Exception {
        RawTools.Rows rows = RawTools.combine(Arrays.asList(first, second), RawTools.Mode.MEAN);
        try {
            int[] row = new int[SIZE];
            rows.row(0, row);
            if (row[0] != value || (reference != null && !rows.meta().file.equals(reference))) {
                throw new AssertionError("Unexpected mean or fallback reference: " + row[0]);
            }
        } finally {
            rows.close();
        }
    }

    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-s14");
        RawFile.useNative = false;
        try {
            File sharp = AlphaSprint8Test.write(root, "sharp.ARW", frame(0, 0, false, false));
            RawFile sampled = new RawFile(sharp);
            try {
                if (AlphaRawStackQuality.sample(sampled).length != 41 * 36) {
                    throw new AssertionError("Expected primary and offset regions");
                }
            } finally {
                sampled.close();
            }
            File aligned = AlphaSprint8Test.write(root, "aligned.ARW", frame(100, 0, false, false));
            File shifted = AlphaSprint8Test.write(root, "shifted.ARW", frame(0, 2, false, false));
            File soft = AlphaSprint8Test.write(root, "soft.ARW", frame(500, 0, true, false));
            expect(sharp, aligned, null, 2050);
            expect(sharp, shifted, null, 2000);
            expect(soft, sharp, sharp, 2000);
            File motion = AlphaSprint8Test.write(root, "motion.ARW", frame(100, 0, false, true));
            RawTools.Rows local = RawTools.combine(Arrays.asList(sharp, motion), RawTools.Mode.MEAN);
            try {
                local.trackMerge();
                int[] row = new int[SIZE];
                int referenceOffset = local.meta().file.equals(sharp) ? 0 : 1900;
                for (int y = 0; y < SIZE; y++) {
                    local.row(y, row);
                    if (y == 0 && row[0] != 2050) throw new AssertionError("Static area was not averaged");
                    if (y == 62 && row[46] != (referenceOffset == 0 ? 2020 : 2080)) {
                        throw new AssertionError("Vertical feathering must see rejection in the next decode band");
                    }
                    if (y == 46) {
                        if (row[46] != 2000 + referenceOffset) {
                            throw new AssertionError("Local motion was averaged");
                        }
                        int expected = referenceOffset == 0 ? 2020 : 2080;
                        if (row[30] != expected || row[31] != expected
                                || row[28] != (referenceOffset == 0 ? 2033 : 2067)
                                || row[26] != (referenceOffset == 0 ? 4643 : 4657)) {
                            throw new AssertionError("The accepted Bayer pair next to the seam was not feathered");
                        }
                    }
                }
                AlphaMergeReport.Result report = local.mergeResult();
                if (report == null || report.referencePixels == 0 || report.mergedPixels == 0
                        || report.referencePixels + report.mergedPixels != SIZE * SIZE
                        || report.boundaryPairs == 0 || report.maxBoundaryDelta != 20 || report.featheredPixels <= 0) {
                    throw new AssertionError("Local merge transition must be measured from real output");
                }
            } finally {
                local.close();
            }
            AlphaSprint8Test.reject(() -> RawTools.combine(Arrays.asList(sharp, aligned),
                    RawTools.Mode.MEAN, (done, total) -> false));
            if (!Arrays.equals(Files.readAllBytes(sharp.toPath()), frame(0, 0, false, false))) {
                throw new AssertionError("Source RAW changed");
            }
            System.out.println("Sprint 14 RAW stack averaging, rejection, fallback and cancellation passed");
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
    }
}
