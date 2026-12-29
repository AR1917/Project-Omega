package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;

public final class AlphaMediaIndexTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    private static void writeBytes(File f, int count) throws Exception {
        f.getParentFile().mkdirs();
        try (FileOutputStream out = new FileOutputStream(f)) {
            out.write(new byte[count]);
        }
    }

    public static void main(String[] args) throws Exception {
        File tmp = File.createTempFile("omega_media_", "");
        tmp.delete();
        tmp.mkdirs();
        try {
            File dcim = new File(tmp, "DCIM/100MSDCF");
            File raw1 = new File(dcim, "DSC00001.ARW");
            File jpg1 = new File(dcim, "DSC00001.JPG");
            File raw2 = new File(dcim, "DSC00002.ARW");
            writeBytes(raw1, 128);
            writeBytes(jpg1, 32);
            writeBytes(raw2, 256);
            raw1.setLastModified(1000L);
            jpg1.setLastModified(1000L);
            raw2.setLastModified(2000L);

            // Safe containment checks
            check(AlphaMediaIndex.resolveWithinRoot(tmp, "DCIM/100MSDCF/DSC00001.ARW") != null, "valid path allowed");
            check(AlphaMediaIndex.resolveWithinRoot(tmp, "../etc/passwd") == null, "parent traversal rejected");
            check(AlphaMediaIndex.resolveWithinRoot(tmp, "DCIM/../../etc/passwd") == null, "nested traversal rejected");
            check(AlphaMediaIndex.resolveWithinRoot(tmp, "bad\0path") == null, "null byte rejected");

            List<AlphaMediaIndex.MediaPair> pairs = AlphaMediaIndex.listPairs(tmp, 10);
            check(pairs.size() == 2, "two media stems indexed");
            // Newest first
            check("100MSDCF/DSC00002".equals(pairs.get(0).baseKey), "newest pair first");
            check(pairs.get(0).previewPath == null && pairs.get(0).rawBytes == 256L, "raw-only pair accurate");
            check("100MSDCF/DSC00001".equals(pairs.get(1).baseKey), "second pair stem");
            check(pairs.get(1).rawPath != null && pairs.get(1).previewPath != null, "raw+jpeg paired");
            check(pairs.get(1).rawBytes == 128L && pairs.get(1).previewBytes == 32L, "pair sizes accurate");

            String json = AlphaMediaIndex.toJson(pairs);
            check(json.contains("\"raw\":\"DCIM/100MSDCF/DSC00001.ARW\""), "json contains raw path");
            check(json.contains("\"preview\":\"DCIM/100MSDCF/DSC00001.JPG\""), "json contains preview path");
            check(json.startsWith("{\"items\":["), "json structure valid");
            new String(json.getBytes(StandardCharsets.UTF_8), StandardCharsets.UTF_8);

            System.out.println("AlphaMediaIndexTest passed");
        } finally {
            deleteRec(tmp);
        }
    }

    private static void deleteRec(File f) {
        if (f.isDirectory()) {
            File[] kids = f.listFiles();
            if (kids != null) {
                for (File k : kids) {
                    deleteRec(k);
                }
            }
        }
        f.delete();
    }
}
