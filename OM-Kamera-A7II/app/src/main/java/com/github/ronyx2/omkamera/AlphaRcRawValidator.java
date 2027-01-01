package com.github.ronyx2.omkamera;

import java.io.File;
import java.util.Locale;

/**
 * Read-only validation of supported Sony ARW containers.
 * Structural validity does not establish capture ownership.
 */
public final class AlphaRcRawValidator {

    private AlphaRcRawValidator() {}

    public static boolean isReadableArw(File file) {
        if (file == null || !file.isFile()
                || file.length() < 8L
                || !file.getName().toLowerCase(Locale.US)
                        .endsWith(".arw")) {
            return false;
        }

        RawFile raw = null;

        try {
            long originalLength = file.length();
            long originalModified = file.lastModified();

            raw = new RawFile(file);

            if (!"SONY".equalsIgnoreCase(raw.make)
                    || !"ILCE-7M2".equalsIgnoreCase(raw.model)
                    || raw.width <= 0
                    || raw.height <= 0
                    || raw.width > 8192
                    || raw.height > 8192
                    || (long) raw.width * raw.height > 40000000L) {
                return false;
            }

            int[] row = new int[raw.width];

            for (int y = 0; y < raw.height; y++) {
                if (Thread.currentThread().isInterrupted()) {
                    return false;
                }
                raw.readBand(y, 1, row);
            }

            return file.length() == originalLength
                    && file.lastModified() == originalModified;

        } catch (Exception e) {
            return false;
        } finally {
            if (raw != null) raw.close();
        }
    }
}
