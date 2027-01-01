package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.RandomAccessFile;
import java.io.IOException;

/**
 * Persistent fail-closed capture marker.
 * No automatic recovery or deletion of unresolved captures.
 */
public final class AlphaRcCaptureJournal {

    private final File marker;

    public AlphaRcCaptureJournal(File directory)
            throws IOException {

        if (directory == null || !directory.isDirectory()) {
            throw new IOException("Invalid journal directory");
        }

        marker = new File(
            directory.getCanonicalFile(),
            "omega_capture_pending.v1");
    }

    public synchronized boolean hasUnresolvedCapture() {
        File parent = marker.getParentFile();
        if (parent == null || !parent.isDirectory()
                || !parent.canRead() || !parent.canWrite()) {
            return true;
        }
        String[] entries = parent.list();
        if (entries == null) return true;
        for (String entry : entries) {
            if (marker.getName().equals(entry)) return true;
        }
        return marker.exists();
    }

    public synchronized boolean begin(long txId)
            throws IOException {

        if (txId <= 0L) {
            throw new IllegalArgumentException("Invalid transaction");
        }

        // Atomic exclusive creation prevents a second
        // authorization from overwriting pending evidence.
        if (!marker.createNewFile()) {
            return false;
        }

        RandomAccessFile out = null;

        try {
            out = new RandomAccessFile(marker, "rw");

            out.writeInt(0x4F4D4547);
            out.writeInt(1);
            out.writeLong(txId);
            out.writeLong(System.currentTimeMillis());
            out.getFD().sync();

            return true;

        } finally {
            if (out != null) out.close();
        }
    }
}
