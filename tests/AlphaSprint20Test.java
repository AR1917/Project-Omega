package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

public final class AlphaSprint20Test {
    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-s20");
        try {
            File dng = root.resolve("stack.dng").toFile();
            byte[] dngBytes = {1, 2, 3};
            Files.write(dng.toPath(), dngBytes);
            AlphaMergeReport.Result report = AlphaMergeReport.uniform(10, 10, 2);
            report.save(dng, "selected.ARW", 2, 3, java.util.Collections.singletonList(
                    new String[]{"shifted.ARW", "sampled region disagreement"}));
            Path sidecar = root.resolve("stack.dng.merge.tsv");
            byte[] first = Files.readAllBytes(sidecar);
            String saved = new String(first, StandardCharsets.UTF_8);
            if (!saved.contains("reference\tselected.ARW\n") || !saved.contains("retained_frames\t2\n")
                    || !saved.contains("rejected_frame\tshifted.ARW\tsampled region disagreement\n")
                    || !saved.contains("feathered_pixels\t0\n")
                    || !saved.contains("merged_pixels\t100\n") || !saved.contains("5\t5\t2\t2\tmerged\n")) {
                throw new AssertionError("Missing source, counts, or map cells");
            }
            AlphaSprint8Test.reject(() -> report.save(dng, "other.ARW", 1, 3, java.util.Collections.<String[]>emptyList()));
            if (!Arrays.equals(first, Files.readAllBytes(sidecar))
                    || !Arrays.equals(dngBytes, Files.readAllBytes(dng.toPath()))
                    || root.toFile().list().length != 2) {
                throw new AssertionError("Sidecar collision disturbed the output");
            }
            System.out.println("Sprint 20 persistent merge report and collision preservation passed");
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
    }
}
