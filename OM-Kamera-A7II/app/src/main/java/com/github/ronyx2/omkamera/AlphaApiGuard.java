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
            return false;
        }
        if (nowMs < windowStartMs || (nowMs - windowStartMs) >= windowMs) {
            windowStartMs = nowMs;
            windowCount = 0;
        }
        if (windowCount >= maxRequestsPerWindow) {
            return false;
        }
        windowCount++;
        return true;
    }

    public boolean isReadOnlyMode() {
        return readOnlyMode;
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
