package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

public final class AlphaSafeWriteExportTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    private static void deleteTree(File dir) {
        File[] children = dir.listFiles();
        if (children != null) {
            for (File child : children) {
                deleteTree(child);
            }
        }
        dir.delete();
    }

    public static void main(String[] args) throws Exception {
        File tmpDir = Files.createTempDirectory("alpha_safe_write_test").toFile();
        try {
            // 1. AlphaSafeWrite creates parent dirs, writes bytes, and overwrites cleanly without leaving .tmp
            File target = new File(new File(tmpDir, "nested"), "payload.bin");
            byte[] first = "FIRST_PAYLOAD".getBytes(StandardCharsets.UTF_8);
            byte[] second = "SECOND_PAYLOAD_LONGER".getBytes(StandardCharsets.UTF_8);
            AlphaSafeWrite.writeAtomic(target, first, 0L);
            check(target.exists() && target.length() == first.length, "initial write succeeded");
            AlphaSafeWrite.writeAtomic(target, second, 0L);
            check(target.exists() && target.length() == second.length, "atomic rename-over overwrite succeeded");
            String[] siblings = target.getParentFile().list();
            check(siblings != null && siblings.length == 1 && "payload.bin".equals(siblings[0]),
                    "no leftover .tmp files after AlphaSafeWrite");

            boolean rejectedNull = false;
            try {
                AlphaSafeWrite.writeAtomic(target, null, 0L);
            } catch (IllegalArgumentException expected) {
                rejectedNull = true;
            }
            check(rejectedNull, "AlphaSafeWrite rejects null payload");

            // 2. AlphaStagedExport does not create a 0-byte final file before publish()
            File exportTarget = new File(tmpDir, "export_final.tiff");
            AlphaStagedExport export = new AlphaStagedExport(exportTarget);
            check(!exportTarget.exists(), "target must not exist before publish()");
            try (FileOutputStream fos = new FileOutputStream(export.staged)) {
                fos.write("STAGED_DATA".getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            }
            export.publish();
            export.close();
            check(exportTarget.exists() && exportTarget.length() == 11, "published file has full payload");
            check(!export.staged.exists(), "staged file moved on publish");

            // 3. Constructor refuses existing target and close() cleans up staging directory
            boolean rejectedExisting = false;
            try {
                new AlphaStagedExport(exportTarget);
            } catch (IOException expected) {
                rejectedExisting = true;
            }
            check(rejectedExisting, "constructor refuses existing target");

            File cancelTarget = new File(tmpDir, "cancelled.tiff");
            AlphaStagedExport cancelled = new AlphaStagedExport(cancelTarget);
            try (FileOutputStream fos = new FileOutputStream(cancelled.staged)) {
                fos.write("ABORTED".getBytes(StandardCharsets.UTF_8));
            }
            cancelled.close();
            check(!cancelTarget.exists() && !cancelled.staged.exists(), "close() cleans up aborted export");

            System.out.println("AlphaSafeWriteExportTest passed");
        } finally {
            deleteTree(tmpDir);
        }
    }
}
