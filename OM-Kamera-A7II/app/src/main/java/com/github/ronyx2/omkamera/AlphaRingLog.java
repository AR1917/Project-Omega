package com.github.ronyx2.omkamera;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Fixed-capacity ring buffer for structured camera telemetry / crash diagnostics (#35).
 * Never touches DCIM original images.
 */
public final class AlphaRingLog {
    private final String[] entries;
    private int head = 0;
    private int count = 0;

    public AlphaRingLog(int capacity) {
        if (capacity <= 0) {
            throw new IllegalArgumentException("capacity must be positive");
        }
        this.entries = new String[capacity];
    }

    private static String sanitize(String s, String fallback) {
        if (s == null) {
            return fallback;
        }
        String clean = s.replace('\r', ' ').replace('\n', ' ');
        return clean.replaceAll("(?i)(password|token|secret)=\\S+", "$1=[REDACTED]");
    }

    public synchronized void record(long uptimeMs, String tag, String message) {
        String safeTag = sanitize(tag, "log");
        String safeMsg = sanitize(message, "");
        entries[head] = uptimeMs + " [" + safeTag + "] " + safeMsg;
        head = (head + 1) % entries.length;
        if (count < entries.length) {
            count++;
        }
    }

    public synchronized List<String> snapshot() {
        List<String> out = new ArrayList<String>(count);
        int start = (head - count + entries.length) % entries.length;
        for (int i = 0; i < count; i++) {
            out.add(entries[(start + i) % entries.length]);
        }
        return Collections.unmodifiableList(out);
    }

    public synchronized int size() {
        return count;
    }

    public synchronized void clear() {
        java.util.Arrays.fill(entries, null);
        head = 0;
        count = 0;
    }
}
