package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.util.List;

/** Full sensor contribution counts and same-CFA boundary differences for a sequential RAW Mean export. */
final class AlphaMergeReport {
    static final int GRID = AlphaRawStackQuality.GRID;
    private static final int FULL = AlphaMergeWeights.FULL;
    private static final int MAX_WEIGHT = RawTools.MAX_GUARDED_FRAMES * FULL;

    static final class Result {
        final byte[] cells;
        final int[] minFrames, maxFrames;
        final long referencePixels, mergedPixels, featheredPixels, boundaryPairs;
        final int maxBoundaryDelta;
        final double meanBoundaryDelta;
        // Over all output pixels, including any reference-only margins.
        final double meanEffectiveFrames, predictedNoiseRmsRatio;
        final long repairedReferencePixels, excludedImpulseSamples;
        private final String[][] matched;

        Result(byte[] cells, int[] minFrames, int[] maxFrames, long referencePixels, long mergedPixels,
               long featheredPixels, long boundaryPairs, long boundaryDelta, int maxBoundaryDelta,
               double meanEffectiveFrames, double predictedNoiseRmsRatio, long repaired,
               long excluded, String[][] exposure) {
            this.cells = cells;
            this.minFrames = minFrames;
            this.maxFrames = maxFrames;
            this.referencePixels = referencePixels;
            this.mergedPixels = mergedPixels;
            this.featheredPixels = featheredPixels;
            this.boundaryPairs = boundaryPairs;
            this.meanBoundaryDelta = boundaryPairs == 0 ? 0 : (double) boundaryDelta / boundaryPairs;
            this.maxBoundaryDelta = maxBoundaryDelta;
            this.meanEffectiveFrames = meanEffectiveFrames;
            this.predictedNoiseRmsRatio = predictedNoiseRmsRatio;
            repairedReferencePixels = repaired;
            excludedImpulseSamples = excluded;
            matched = exposure;
        }

        void save(File dng, String referenceName, int retained, int inputs, List<String[]> rejected) throws IOException {
            File target = new File(dng.getParentFile(), dng.getName() + ".merge.tsv");
            AlphaStagedExport export = new AlphaStagedExport(target);
            try {
                try (Writer writer = new OutputStreamWriter(RawTools.open(export.staged), "UTF-8")) {
                    writer.write("alpha_raw_mean_report\t3\n");
                    writer.write("dng\t" + field(dng.getName()) + "\nreference\t" + field(referenceName) + "\n");
                    writer.write("input_frames\t" + inputs + "\nretained_frames\t" + retained + "\n");
                    writer.write("reference_pixels\t" + referencePixels + "\nmerged_pixels\t" + mergedPixels + "\n");
                    writer.write("feathered_pixels\t" + featheredPixels + "\n");
                    writer.write("repaired_reference_pixels\t" + repairedReferencePixels
                            + "\nexcluded_impulse_samples\t" + excludedImpulseSamples + "\n");
                    writer.write("exposure_matched_frames\t" + matched.length + "\n");
                    for (String[] frame : matched) {
                        writer.write("exposure_gain\t" + field(frame[0]) + "\t" + frame[1] + "\n");
                    }
                    writer.write("noise_model\tindependent_equal_variance_after_matching_fixed_weights\n");
                    writer.write("mean_effective_frames\t" + meanEffectiveFrames
                            + "\npredicted_noise_rms_ratio\t" + predictedNoiseRmsRatio + "\n");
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

        String benefitLabel(boolean english) {
            String frames = Double.toString(Math.round(meanEffectiveFrames * 10) / 10.0);
            long noise = Math.round(predictedNoiseRmsRatio * 100);
            if (english) return frames + " effective frames · est. noise " + noise + "% of single";
            return frames.replace('.', ',') + " eff. Bilder · Rauschen ca. " + noise + "% vom Einzelbild";
        }

        String summary() {
            return "RAW Mean reference pixels " + referencePixels + ", merged pixels " + mergedPixels
                    + ", feathered pixels " + featheredPixels + ", boundary pairs " + boundaryPairs + ", mean boundary residual "
                    + Math.round(meanBoundaryDelta * 10) / 10.0 + ", max " + maxBoundaryDelta
                    + ", repaired reference pixels " + repairedReferencePixels + ", skipped impulses "
                    + excludedImpulseSamples + ", matched exposures " + matched.length
                    + ", mean effective frames " + Math.round(meanEffectiveFrames * 100) / 100.0
                    + ", predicted RMS noise ratio (independent equal variance) "
                    + Math.round(predictedNoiseRmsRatio * 1000) / 1000.0;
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
    private long repaired, excluded;
    private final List<String[]> matched = new java.util.ArrayList<String[]>();

    void exposure(String name, int gain) {
        matched.add(new String[]{name, Double.toString((double) gain / AlphaExposureMatch.ONE)});
    }

    void impulses(int y, int repairs, int exclusions) {
        if (y != nextRow || y >= height) return;
        repaired += repairs;
        excluded += exclusions;
    }

    // For each pixel S = sum(w), Q = sum(w*w). Bin by the denominator
    // so both S*S/Q and Q/(S*S) need division only at the end of the export.
    private final long[] squaredTotalByQ = new long[MAX_WEIGHT * FULL + 1];
    private final long[] qByTotal = new long[MAX_WEIGHT + 1];
    private byte[] deficit;
    private int bandPixels;

    AlphaMergeReport(int width, int height) {
        this.width = width;
        this.height = height;
        merged = new boolean[2][width];
        residual = new int[2][width];
        for (int col = 0; col < GRID; col++) {
            columnEnds[col] = (int) (((long) (col + 1) * width + GRID - 1) / GRID);
        }
    }

    void beginBand(int pixels) {
        bandPixels = pixels;
        if (deficit != null) {
            if (deficit.length < pixels) deficit = null;
            else java.util.Arrays.fill(deficit, 0, pixels, (byte) 0);
        }
    }

    // Q = FULL*S - sum(w*(FULL-w)). Full and rejected weights add zero.
    // The largest deficit is 24*4 = 96, so one signed byte per band pixel suffices.
    void recordWeight(int index, int weight) {
        if (deficit == null) deficit = new byte[bandPixels];
        deficit[index] += weight * (FULL - weight);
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
                    int total = weights == null ? FULL * count : weights[offset + x];
                    int q = FULL * total;
                    if (total < FULL * count) {
                        featheredPixels++;
                        q -= deficit[offset + x];
                    }
                    squaredTotalByQ[q] += total * total;
                    qByTotal[total] += q;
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
        if (nextRow != height) return null;
        double effective = referencePixels, variance = referencePixels;
        for (int q = 1; q < squaredTotalByQ.length; q++) effective += (double) squaredTotalByQ[q] / q;
        for (int s = 1; s < qByTotal.length; s++) variance += (double) qByTotal[s] / (s * s);
        double pixels = referencePixels + mergedPixels;
        return result(min, max, referencePixels, mergedPixels, featheredPixels, pairs, sum, maxDelta,
                effective / pixels, Math.sqrt(variance / pixels), repaired, excluded, matched.toArray(new String[0][]));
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
        return result(counts, counts, frames == 1 ? pixels : 0, frames > 1 ? pixels : 0, 0, 0, 0, 0,
                frames, Math.sqrt(1.0 / frames), 0, 0, new String[0][]);
    }

    private static Result result(int[] min, int[] max, long reference, long merged, long feathered, long pairs,
                                 long sum, int peak, double meanEffectiveFrames, double predictedNoiseRmsRatio,
                                 long repaired, long excluded, String[][] matched) {
        byte[] cells = new byte[GRID * GRID];
        for (int i = 0; i < cells.length; i++) {
            cells[i] = max[i] == 0 ? 3 : max[i] == 1 ? 0 : min[i] == 1 ? (byte) 2 : 1;
        }
        return new Result(cells, min.clone(), max.clone(), reference, merged, feathered, pairs, sum, peak,
                meanEffectiveFrames, predictedNoiseRmsRatio, repaired, excluded, matched);
    }
}
