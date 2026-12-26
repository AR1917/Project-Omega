package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.util.Arrays;

/** Compare direct and shared-window samples on all legal offsets of genuine ARW files. */
public final class AlignmentReplay {
    private static final class CountedRaw extends RawFile {
        int reads, rows;
        CountedRaw(File file) throws IOException {
            super(file);
            transientIo = true;
        }
        @Override public void readBand(int y, int n, int[] out) throws IOException {
            reads++;
            rows += n;
            super.readBand(y, n, out);
        }
    }

    public static void main(String[] paths) throws IOException {
        RawFile.useNative = false;
        for (String path : paths) {
            CountedRaw raw = new CountedRaw(new File(path));
            try {
                int[] phases = new int[4 * AlphaRawStackQuality.MAX_SAMPLES];
                int[] baseline = AlphaRawStackQuality.sample(raw, phases);
                raw.rows = raw.reads = 0;
                AlphaRawStackQuality.SearchWindow window = new AlphaRawStackQuality.SearchWindow(raw);
                int calls = raw.reads, rows = raw.rows;
                int[] scratch = new int[baseline.length];
                int shifts = 0;
                raw.rows = raw.reads = 0;
                for (int dy = -4; dy <= 4; dy += 2) {
                    for (int dx = -4; dx <= 4; dx += 2) {
                        int[] direct = dx == 0 && dy == 0 ? baseline :
                                AlphaRawStackQuality.shiftedSample(raw, new int[]{dx, dy});
                        if (!window.copy(dx, dy, scratch) || !Arrays.equals(direct, scratch)) {
                            throw new AssertionError("Mismatch at " + dx + "," + dy);
                        }
                        shifts++;
                    }
                }
                System.out.println(raw.file.getName() + " " + raw.model + " " + raw.width + "x" + raw.height
                        + " " + raw.bitsPerSample + "-bit compression=" + raw.compression
                        + " shifts=" + shifts + " exact_samples=" + shifts * baseline.length
                        + " direct_reads=" + raw.reads + " direct_rows=" + raw.rows
                        + " window_reads=" + calls + " window_rows=" + rows);
            } finally {
                raw.close();
            }
        }
    }
}
