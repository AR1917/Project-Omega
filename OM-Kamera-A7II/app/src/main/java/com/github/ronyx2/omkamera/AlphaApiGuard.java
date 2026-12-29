package com.github.ronyx2.omkamera;

/**
 * Read-only mode guard, sliding-window rate limiter, and schema version helper
 * for the camera Wi-Fi HTTP API (#50, #51, #53).
 */
public final class AlphaApiGuard {
    public static final int SCHEMA_VERSION = 1;

    private final boolean readOnlyMode;
    private final int maxRequestsPerWindow;
    private final long windowMs;
    private long windowStartMs = 0L;
    private int windowCount = 0;
    private long rejectedCount = 0L;

    public AlphaApiGuard(boolean readOnlyMode, int maxRequestsPerWindow, long windowMs) {
        if (maxRequestsPerWindow <= 0 || windowMs <= 0L) {
            throw new IllegalArgumentException("Rate limit parameters must be positive");
        }
        this.readOnlyMode = readOnlyMode;
        this.maxRequestsPerWindow = maxRequestsPerWindow;
        this.windowMs = windowMs;
    }

    public synchronized boolean allowRequest(long nowMs, boolean mutating) {
        if (readOnlyMode && mutating) {
            rejectedCount++;
            return false;
        }
        if (nowMs < windowStartMs || (nowMs - windowStartMs) >= windowMs) {
            windowStartMs = nowMs;
            windowCount = 0;
        }
        if (windowCount >= maxRequestsPerWindow) {
            rejectedCount++;
            return false;
        }
        windowCount++;
        return true;
    }

    public synchronized long rejectedCount() {
        return rejectedCount;
    }

    public boolean isReadOnlyMode() {
        return readOnlyMode;
    }

    /** Constant-time string comparison to avoid timing leaks on access codes/tokens (#55). */
    public static boolean constantTimeEquals(String expected, String provided) {
        if (expected == null || provided == null) {
            return false;
        }
        int diff = expected.length() ^ provided.length();
        int len = Math.min(expected.length(), provided.length());
        for (int i = 0; i < len; i++) {
            diff |= expected.charAt(i) ^ provided.charAt(i);
        }
        return diff == 0;
    }

    public static boolean isMutatingPath(String path) {
        if (path == null) {
            return false;
        }
        return path.equals("/api/set")
                || path.equals("/api/shoot")
                || path.equals("/api/exposure")
                || path.equals("/api/af")
                || path.equals("/api/fp")
                || path.equals("/api/ael")
                || path.equals("/api/clock")
                || path.equals("/api/ftp")
                || path.equals("/api/key")
                || path.equals("/api/longtimes");
    }

    public static String errorJson(String code) {
        String safe = code == null ? "error" : code.replace('"', '_');
        return "{\"schema\":" + SCHEMA_VERSION + ",\"error\":\"" + safe + "\"}";
    }
}
