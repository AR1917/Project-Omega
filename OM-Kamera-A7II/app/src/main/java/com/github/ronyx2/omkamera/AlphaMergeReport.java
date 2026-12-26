package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.util.List;

/** Full sensor contribution counts and same-CFA boundary differences for a sequential RAW Mean export. */
final class AlphaMergeReport {
    static final int GRID = AlphaRawStackQuality.GRID;

    static final class Result {
        final byte[] cells;
        final int[] minFrames, maxFrames;
        final long referencePixels, mergedPixels, featheredPixels, boundaryPairs;
        final int maxBoundaryDelta;
        final double meanBoundaryDelta;

        Result(byte[] cells, int[] minFrames, int[] maxFrames, long referencePixels, long mergedPixels,
               long featheredPixels, long boundaryPairs, long boundaryDelta, int maxBoundaryDelta) {
            this.cells = cells;
            this.minFrames = minFrames;
            this.maxFrames = maxFrames;
            this.referencePixels = referencePixels;
            this.mergedPixels = mergedPixels;
            this.featheredPixels = featheredPixels;
            this.boundaryPairs = boundaryPairs;
            this.meanBoundaryDelta = boundaryPairs == 0 ? 0 : (double) boundaryDelta / boundaryPairs;
            this.maxBoundaryDelta = maxBoundaryDelta;
        }

        void save(File dng, String referenceName, int retained, int inputs, List<String[]> rejected) throws IOException {
            File target = new File(dng.getParentFile(), dng.getName() + ".merge.tsv");
            AlphaStagedExport export = new AlphaStagedExport(target);
            try {
                try (Writer writer = new OutputStreamWriter(RawTools.open(export.staged), "UTF-8")) {
                    writer.write("alpha_raw_mean_report\t2\n");
                    writer.write("dng\t" + field(dng.getName()) + "\nreference\t" + field(referenceName) + "\n");
                    writer.write("input_frames\t" + inputs + "\nretained_frames\t" + retained + "\n");
                    writer.write("reference_pixels\t" + referencePixels + "\nmerged_pixels\t" + mergedPixels + "\n");
                    writer.write("feathered_pixels\t" + featheredPixels + "\n");
                    writer.write("boundary_pairs\t" + boundaryPairs + "\nmean_boundary_dn\t" + meanBoundaryDelta
                            + "\nmax_boundary_dn\t" + maxBoundaryDelta + "\n");
                    for (String[] frame : rejected) {
                        writer.write("rejected_frame\t" + field(frame[0]) + "\t" + field(frame[1]) + "\n");
                    }
                    writer.write("row\tcolumn\tmin_frames\tmax_frames\tregion\n");
                    for (int i = 0; i < cells.length; i++) {
                        String category = cells[i] == 3 ? "empty" : cells[i] == 2 ? "mixed"
                                : cells[i] == 1 ? "merged" : "reference";
                        writer.write((i / GRID + 1) + "\t" + (i % GRID + 1) + "\t"
                                + minFrames[i] + "\t" + maxFrames[i] + "\t" + category + "\n");
                    }
                }
                export.publish();
            } finally {
                export.close();
            }
        }

        private static String field(String name) {
            return name.replace('\t', ' ').replace('\r', ' ').replace('\n', ' ');
        }

        String summary() {
            return "RAW Mean reference pixels " + referencePixels + ", merged pixels " + mergedPixels
                    + ", feathered pixels " + featheredPixels + ", boundary pairs " + boundaryPairs + ", mean boundary residual "
                    + Math.round(meanBoundaryDelta * 10) / 10.0 + ", max " + maxBoundaryDelta;
        }
    }

    private final int width, height;
    private final int[] min = new int[GRID * GRID], max = new int[GRID * GRID];
    private final int[] columnEnds = new int[GRID];
    private final boolean[][] merged;
    private final int[][] residual;
    private int nextRow;
    private long referencePixels, mergedPixels, featheredPixels, pairs, sum;
    private int maxDelta;

    AlphaMergeReport(int width, int height) {
        this.width = width;
        this.height = height;
        merged = new boolean[2][width];
        residual = new int[2][width];
        for (int col = 0; col < GRID; col++) {
            columnEnds[col] = (int) (((long) (col + 1) * width + GRID - 1) / GRID);
        }
    }

    void row(int y, int[] output, int[] original, byte[] counts, byte[] weights, int offset, int left, int right) {
        if (y != nextRow || y >= height) return;
        int tile = y * GRID / height * GRID;
        boolean[] previous = merged[y & 1];
        int[] previousResidual = residual[y & 1];
        for (int col = 0, x = 0; col < GRID; col++, tile++) {
            for (; x < columnEnds[col]; x++) {
                int count = x >= left && x < right ? counts[offset + x] : 1;
                if (min[tile] == 0 || count < min[tile]) min[tile] = count;
                max[tile] = Math.max(max[tile], count);
                boolean blended = count > 1;
                if (blended) {
                    mergedPixels++;
                    if (weights != null && weights[offset + x] < AlphaMergeWeights.FULL * count) featheredPixels++;
                } else referencePixels++;
                int delta = output[x] - original[offset + x];
                if (x >= 2 && previous[x - 2] != blended) boundary(delta, previousResidual[x - 2]);
                if (y >= 2 && previous[x] != blended) boundary(delta, previousResidual[x]);
                previous[x] = blended;
                previousResidual[x] = delta;
            }
        }
        nextRow++;
    }

    private void boundary(int a, int b) {
        int difference = Math.abs(a - b);
        pairs++;
        sum += difference;
        maxDelta = Math.max(maxDelta, difference);
    }

    Result complete() {
        return nextRow == height ? result(min, max, referencePixels, mergedPixels, featheredPixels, pairs, sum, maxDelta) : null;
    }

    static Result uniform(int width, int height, int frames) {
        int[] counts = new int[GRID * GRID];
        for (int y = 0; y < GRID; y++) {
            for (int x = 0; x < GRID; x++) {
                if (((long) y * height + GRID - 1) / GRID != ((long) (y + 1) * height + GRID - 1) / GRID
                        && ((long) x * width + GRID - 1) / GRID != ((long) (x + 1) * width + GRID - 1) / GRID) {
                    counts[y * GRID + x] = frames;
                }
            }
        }
        long pixels = (long) width * height;
        return result(counts, counts, frames == 1 ? pixels : 0, frames > 1 ? pixels : 0, 0, 0, 0, 0);
    }

    private static Result result(int[] min, int[] max, long reference, long merged, long feathered, long pairs, long sum, int peak) {
        byte[] cells = new byte[GRID * GRID];
        for (int i = 0; i < cells.length; i++) {
            cells[i] = max[i] == 0 ? 3 : max[i] == 1 ? 0 : min[i] == 1 ? (byte) 2 : 1;
        }
        return new Result(cells, min.clone(), max.clone(), reference, merged, feathered, pairs, sum, peak);
    }
}
