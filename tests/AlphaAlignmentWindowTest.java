package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Random;

public final class AlphaAlignmentWindowTest {
    private static final int SIZE = 128;

    private static final class CountedRaw extends RawFile {
        int reads, rows;

        CountedRaw(File file) throws IOException {
            super(file);
            transientIo = true;
            for (int i = 0; i < 4; i++) black[i] = 129 + i * 321;
        }

        @Override public void readBand(int y, int n, int[] out) throws IOException {
            reads++;
            rows += n;
            super.readBand(y, n, out);
        }
    }

    private static ByteBuffer fixture() {
        ByteBuffer b = ByteBuffer.wrap(Arrays.copyOf(
                AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000),
                256 + SIZE * SIZE * 2)).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(66 + 8, SIZE);
        b.putInt(66 + 12 + 8, SIZE);
        b.putInt(66 + 5 * 12 + 8, SIZE * SIZE * 2);
        b.position(256);
        Random random = new Random(22);
        while (b.hasRemaining()) b.putShort((short) random.nextInt(19500));
        return b;
    }

    private static void checkPhases(CountedRaw raw, ByteBuffer data, int[] samples, int[] phases) {
        int i = 0;
        int passes = raw.cropW >= 96 && raw.cropH >= 96 ? 2 : 1;
        for (int pass = 0; pass < passes; pass++) {
            for (int r = 0; r < 5 - pass; r++) {
                int top = raw.cropY + raw.cropH * (2 * r + 1 + pass) / 10 - 6;
                for (int c = 0; c < 5 - pass; c++) {
                    int left = raw.cropX + raw.cropW * (2 * c + 1 + pass) / 10 - 6;
                    for (int y = top; y < top + 12; y += 2) {
                        for (int x = left; x < left + 12; x += 2, i++) {
                            int sum = 0;
                            for (int p = 0; p < 4; p++) {
                                int px = x + ((p ^ x) & 1);
                                int py = y + (((p / 2) ^ y) & 1);
                                int code = data.getShort(256 + 2 * (py * SIZE + px)) & 65535;
                                if (phases[4 * i + p] != code) throw new AssertionError("CFA phase mismatch");
                                if (raw.cfa[p] == 1) {
                                    int v = (code - raw.black[p]) * 1024 / (raw.white - raw.black[p]);
                                    sum += Math.max(0, Math.min(1024, v));
                                }
                            }
                            if (samples[i] != sum / 2) throw new AssertionError("Green sample mismatch");
                        }
                    }
                }
            }
        }
        if (i != samples.length || phases[4 * i] != -1) throw new AssertionError("Sample extent");
    }

    private static void compare(CountedRaw raw, ByteBuffer data, int w, int h, int x, int y)
            throws IOException {
        raw.width = w;
        raw.height = h;
        raw.cropX = x;
        raw.cropY = y;
        raw.cropW = w - 2 * x;
        raw.cropH = h - 2 * y;
        int[] phases = new int[4 * AlphaRawStackQuality.MAX_SAMPLES + 1];
        Arrays.fill(phases, -1);
        raw.reads = raw.rows = 0;
        int[] baseline = AlphaRawStackQuality.sample(raw, phases);
        if (raw.cropW < 60 || raw.cropH < 60) {
            if (baseline != null || raw.reads != 0) throw new AssertionError("Tiny frame");
            return;
        }
        checkPhases(raw, data, baseline, phases);
        int bands = raw.cropW >= 96 && raw.cropH >= 96 ? 9 : 5;
        if (raw.reads != bands || raw.rows != bands * 12) throw new AssertionError("Phase reread");
        raw.reads = raw.rows = 0;
        AlphaRawStackQuality.SearchWindow window = new AlphaRawStackQuality.SearchWindow(raw);
        if (raw.reads > bands || raw.rows > bands * 20) throw new AssertionError("Window reread");
        int[] actual = new int[baseline.length];
        for (int dy = -4; dy <= 4; dy += 2) {
            for (int dx = -4; dx <= 4; dx += 2) {
                int[] expected = AlphaRawStackQuality.shiftedSample(raw, new int[]{dx, dy});
                if (window.copy(dx, dy, actual) != (expected != null)
                        || (expected != null && !Arrays.equals(expected, actual))) {
                    throw new AssertionError("Window mismatch at " + dx + "," + dy);
                }
            }
        }
        if (window.copy(1, 0, actual) || window.copy(0, -1, actual)) throw new AssertionError("Odd shift");
    }

    private static void counts(CountedRaw raw) throws IOException {
        int[] baseline = AlphaRawStackQuality.sample(raw);
        raw.reads = raw.rows = 0;
        int[] reference = null;
        for (int y = -4; y <= 4; y += 2) {
            for (int x = -4; x <= 4; x += 2) {
                if (x == 0 && y == 0) continue;
                int[] direct = AlphaRawStackQuality.shiftedSample(raw, new int[]{x, y});
                if (x == -4 && y == 2) reference = direct;
            }
        }
        int oldReads = raw.reads, oldRows = raw.rows;
        raw.reads = raw.rows = 0;
        AlphaRawStackQuality.Alignment match = AlphaRawStackQuality.alignment(
                raw, reference, AlphaRawStackQuality.detail(reference), baseline);
        if (!Arrays.equals(match.shift, new int[]{-4, 2}) || !Arrays.equals(match.samples, reference)
                || match.geometry != null) throw new AssertionError("Alignment or preview mismatch");
        if (oldReads != 216 || oldRows != 2592 || raw.reads != 9 || raw.rows != 180) {
            throw new AssertionError("Unexpected alignment I/O");
        }
        System.out.println("RAW shift search " + oldReads + " to " + raw.reads
                + " band reads, " + oldRows + " to " + raw.rows + " decoded rows");
    }

    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-alignment");
        ByteBuffer data = fixture();
        File file = AlphaSprint8Test.write(root, "grid.ARW", data.array());
        RawFile.useNative = false;
        CountedRaw raw = new CountedRaw(file);
        try {
            for (int[] cfa : new int[][]{{0,1,1,2}, {1,0,2,1}, {2,1,1,0}, {1,2,0,1}}) {
                System.arraycopy(cfa, 0, raw.cfa, 0, 4);
                compare(raw, data, 59, 64, 0, 0);
                compare(raw, data, 60, 60, 0, 0);
                compare(raw, data, 71, 63, 0, 0);
                compare(raw, data, 79, 92, 0, 2);
                compare(raw, data, 95, 97, 0, 0);
                compare(raw, data, 96, 96, 0, 0);
                compare(raw, data, 109, 127, 2, 4);
            }
            counts(raw);
        } finally {
            raw.close();
            Files.delete(file.toPath());
            Files.delete(root);
        }
    }
}
