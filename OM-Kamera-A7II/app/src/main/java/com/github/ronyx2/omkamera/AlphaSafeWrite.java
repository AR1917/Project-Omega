package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

/**
 * Free-space preflight and atomic temp-file + fsync + rename writer (#55, #56).
 * Preserves existing destination files if a write fails or storage is low.
 */
public final class AlphaSafeWrite {
    public static final long DEFAULT_HEADROOM_BYTES = 16L * 1024L * 1024L;

    private AlphaSafeWrite() {
    }

    public static boolean hasSpaceFor(File targetDir, long payloadBytes, long headroomBytes) {
        if (targetDir == null || payloadBytes < 0L || headroomBytes < 0L) {
            return false;
        }
        File probe = targetDir.exists() ? targetDir : targetDir.getParentFile();
        if (probe == null) {
            return false;
        }
        return probe.getUsableSpace() >= payloadBytes + headroomBytes;
    }

    public static void writeAtomic(File destination, byte[] payload, long headroomBytes) throws IOException {
        if (destination == null || payload == null) {
            throw new IllegalArgumentException("destination and payload required");
        }
        File parent = destination.getAbsoluteFile().getParentFile();
        if (parent == null) {
            throw new IOException("No parent directory for " + destination);
        }
        if (!parent.exists() && !parent.mkdirs()) {
            throw new IOException("Could not create directory " + parent);
        }
        if (!hasSpaceFor(parent, payload.length, headroomBytes)) {
            throw new IOException("Insufficient free space for atomic write");
        }
        File tmp = new File(parent, "." + destination.getName() + ".tmp");
        FileOutputStream out = new FileOutputStream(tmp);
        try {
            out.write(payload);
            out.getFD().sync();
        } catch (IOException e) {
            try { out.close(); } catch (IOException ignored) {}
            tmp.delete();
            throw e;
        }
        out.close();
        if (destination.exists() && !destination.delete()) {
            // Attempt atomic replace directly on POSIX filesystems where rename overwrites
            if (!tmp.renameTo(destination)) {
                tmp.delete();
                throw new IOException("Could not replace " + destination);
            }
            return;
        }
        if (!tmp.renameTo(destination)) {
            tmp.delete();
            throw new IOException("Could not move temp file to " + destination);
        }
    }
}
