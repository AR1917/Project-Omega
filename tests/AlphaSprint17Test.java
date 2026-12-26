package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

public final class AlphaSprint17Test {
    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-s17");
        File output = root.resolve("stack.dng").toFile();
        byte[] complete = {1, 4, 7};
        try {
            AlphaStagedExport export = new AlphaStagedExport(output);
            try {
                Files.write(export.staged.toPath(), complete);
                if (output.exists()) throw new AssertionError("Pending output is visible as final");
                export.publish();
            } finally {
                export.close();
            }
            if (!Arrays.equals(complete, Files.readAllBytes(output.toPath()))) {
                throw new AssertionError("Published bytes changed");
            }
            AlphaSprint8Test.reject(() -> new AlphaStagedExport(output));
            File cancelled = root.resolve("cancelled.dng").toFile();
            AlphaStagedExport unfinished = new AlphaStagedExport(cancelled);
            Files.write(unfinished.staged.toPath(), complete);
            unfinished.close();
            if (cancelled.exists() || root.toFile().list().length != 1) {
                throw new AssertionError("Cancel left output or staging debris");
            }
            System.out.println("Sprint 17 staged publish, collision prevention and cancellation passed");
        } finally {
            Files.deleteIfExists(output.toPath());
            Files.delete(root);
        }
    }
}
