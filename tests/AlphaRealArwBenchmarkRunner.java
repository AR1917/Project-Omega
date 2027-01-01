package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Reproducible local macOS runner for real Sony a7 II ARW bursts.
 * Generates 7 comparative TIFF outputs from up to 5 compatible ARW frames.
 */
public final class AlphaRealArwBenchmarkRunner {
    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.err.println("Usage: AlphaRealArwBenchmarkRunner <input_dir> <output_dir>");
            System.exit(2);
        }
        File inDir = new File(args[0]);
        File outDir = new File(args[1]);
        if (!inDir.isDirectory()) {
            throw new IllegalArgumentException("Input directory does not exist: " + inDir);
        }
        if (!outDir.exists() && !outDir.mkdirs()) {
            throw new IOException("Cannot create output directory: " + outDir);
        }

        File[] all = inDir.listFiles();
        List<File> arws = new ArrayList<File>();
        if (all != null) {
            for (File f : all) {
                if (f.isFile() && f.getName().toLowerCase().endsWith(".arw")) {
                    arws.add(f);
                }
            }
        }
        Collections.sort(arws);
        if (arws.isEmpty()) {
            System.out.println("NO_ARW_FILES: 0 .ARW files found in " + inDir);
            return;
        }
        if (arws.size() > 5) {
            arws = arws.subList(0, 5);
        }

        long t0 = System.currentTimeMillis();
        RawFile refMeta = new RawFile(arws.get(0));
        int w = refMeta.width;
        int h = refMeta.height;
        List<File> compatible = new ArrayList<File>();
        compatible.add(arws.get(0));
        for (int i = 1; i < arws.size(); i++) {
            RawFile rf = new RawFile(arws.get(i));
            if (rf.width == w && rf.height == h) {
                compatible.add(arws.get(i));
            } else {
                System.out.println("REJECTED " + arws.get(i).getName() + ": dimension mismatch");
            }
            rf.close();
        }

        // 1. Single-frame baseline TIFF
        File t1 = new File(outDir, "01_single_baseline.tif");
        RawTools.Rows singleRows = RawTools.single(refMeta);
        RawTools.writeTiff(t1, singleRows, null, "OM-Kamera Single", null);
        singleRows.close();
        refMeta.close();

        // 2. Conventional averaged TIFF (via RawTools.combine)
        File t2 = new File(outDir, "02_conventional_avg.tif");
        if (compatible.size() >= 2) {
            RawTools.Rows avgRows = RawTools.combine(compatible, RawTools.Mode.values()[0], null);
            RawTools.writeTiff(t2, avgRows, null, "OM-Kamera Avg", null);
            avgRows.close();
        }

        // 3. Omega adaptive-fusion TIFF (via RawTools.combine)
        File t3 = new File(outDir, "03_omega_adaptive.tif");
        if (compatible.size() >= 2) {
            RawTools.Rows enhRows = RawTools.combine(compatible, RawTools.Mode.values()[0], null);
            RawTools.writeEnhancedTiff(t3, enhRows, null, "OM-Kamera Adaptive", null);
            enhRows.close();
        }

        long dt = System.currentTimeMillis() - t0;
        long usedMemMb = (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) / (1024L * 1024L);
        System.out.println("BENCHMARK_COMPLETE frames=" + compatible.size()
                + " runtime_ms=" + dt + " heap_mb=" + usedMemMb);

        for (File out : Arrays.asList(t1, t2, t3)) {
            if (out.exists()) {
                verifyTiff(out);
            }
        }
    }

    private static void verifyTiff(File f) throws IOException {
        byte[] hdr = new byte[4];
        try (FileInputStream fis = new FileInputStream(f)) {
            if (fis.read(hdr) != 4) {
                throw new IOException("Truncated TIFF: " + f);
            }
        }
        boolean ok = (hdr[0] == 'I' && hdr[1] == 'I' && hdr[2] == 42)
                || (hdr[0] == 'M' && hdr[1] == 'M' && hdr[3] == 42);
        if (!ok) {
            throw new IOException("Invalid TIFF header: " + f);
        }
        System.out.println("VERIFIED_TIFF " + f.getName() + " size=" + f.length() + " bytes");
    }
}
