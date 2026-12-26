package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.util.UUID;

/** Stage an export on the destination filesystem and publish after the writer closes. */
final class AlphaStagedExport {
    private final File target;
    private final File directory;
    final File staged;

    AlphaStagedExport(File target) throws IOException {
        this.target = target;
        File parent = target.getAbsoluteFile().getParentFile();
        if (!parent.isDirectory() && !parent.mkdirs() && !parent.isDirectory()) {
            throw new IOException("Output directory unavailable");
        }
        if (target.exists()) throw new IOException("Output already exists: " + target.getName());
        directory = new File(parent, ".alpha-pending-" + UUID.randomUUID());
        if (!directory.mkdir()) throw new IOException("Cannot create pending export");
        staged = new File(directory, target.getName());
    }

    void publish() throws IOException {
        if (!staged.isFile() || staged.length() == 0) throw new IOException("Empty pending export");
        if (!target.createNewFile()) throw new IOException("Output already exists: " + target.getName());
        if (!staged.renameTo(target)) {
            target.delete();
            throw new IOException("Cannot publish export: " + target.getName());
        }
    }

    void close() {
        staged.delete();
        directory.delete();
    }
}
