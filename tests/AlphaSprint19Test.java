package com.github.ronyx2.omkamera;

import java.util.Arrays;

public final class AlphaSprint19Test {
    public static void main(String[] args) {
        AlphaMergeReport report = new AlphaMergeReport(10, 10);
        int[] reference = new int[10];
        int[] output = new int[10];
        byte[] counts = new byte[10];
        // A real edge in the original must not be counted as an introduced seam.
        Arrays.fill(reference, 0, 5, 1200);
        Arrays.fill(reference, 5, 10, 3000);
        for (int y = 0; y < 10; y++) {
            for (int x = 0; x < 10; x++) {
                counts[x] = (byte) (x < 5 ? 1 : 3);
                output[x] = reference[x] + (x < 5 ? 0 : 24);
            }
            report.row(y, output, reference, counts, null, 0, 0, 10);
            // Requests for a row already accounted for must not double its contribution.
            report.row(y, output, reference, counts, null, 0, 0, 10);
        }
        AlphaMergeReport.Result result = report.complete();
        if (result == null || result.referencePixels != 50 || result.mergedPixels != 50
                || result.boundaryPairs != 20 || result.maxBoundaryDelta != 24
                || result.meanBoundaryDelta != 24) {
            throw new AssertionError("Contribution and seam statistics must follow the emitted pixels");
        }
        if (result.cells[1] != 0 || result.cells[2] != 2 || result.cells[3] != 1
                || result.minFrames[2] != 1 || result.maxFrames[2] != 3) {
            throw new AssertionError("Map must label reference, mixed and merged cells");
        }

        AlphaMergeReport vertical = new AlphaMergeReport(10, 10);
        Arrays.fill(reference, 2000);
        for (int y = 0; y < 10; y++) {
            Arrays.fill(counts, (byte) (y < 4 ? 1 : 2));
            Arrays.fill(output, y < 4 ? 2000 : 2016);
            vertical.row(y, output, reference, counts, null, 0, 0, 10);
        }
        if (vertical.complete().boundaryPairs != 20 || vertical.complete().maxBoundaryDelta != 16) {
            throw new AssertionError("Vertical same-CFA seam accounting");
        }
        if (new AlphaMergeReport(10, 10).complete() != null) {
            throw new AssertionError("Incomplete rows must not give a final report");
        }
        AlphaMergeReport.Result single = AlphaMergeReport.uniform(1, 1, 1);
        if (single.referencePixels != 1 || single.cells[0] != 0 || single.cells[1] != 3) {
            throw new AssertionError("Single-image reports must mark empty blocks");
        }
        System.out.println("Sprint 19 actual contribution counts, mixed regions and same-CFA seams passed");
    }
}
