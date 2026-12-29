package com.github.ronyx2.omkamera;

import java.util.HashMap;
import java.util.Map;

/**
 * Stores per-lens focus-bracketing step calibration (step count and settle delay) (#32).
 * Host-testable with zero Android dependencies. Distinct from AlphaLensCalibration (optical).
 */
public final class AlphaFocusStepCalibration {
    public static final class Profile {
        public final String lensId;
        public final int focusStepSize;
        public final int settleDelayMs;

        public Profile(String lensId, int focusStepSize, int settleDelayMs) {
            if (lensId == null || lensId.trim().isEmpty()) {
                throw new IllegalArgumentException("lensId required");
            }
            if (focusStepSize <= 0 || focusStepSize > 100 || settleDelayMs < 0 || settleDelayMs > 5000) {
                throw new IllegalArgumentException("Invalid focus calibration parameters");
            }
            this.lensId = lensId.trim();
            this.focusStepSize = focusStepSize;
            this.settleDelayMs = settleDelayMs;
        }
    }

    private final Map<String, Profile> profiles = new HashMap<String, Profile>();
    private final Profile fallback;

    public AlphaFocusStepCalibration() {
        this.fallback = new Profile("default", 3, 250);
    }

    public synchronized void put(Profile profile) {
        if (profile == null) {
            throw new IllegalArgumentException("profile required");
        }
        profiles.put(profile.lensId, profile);
    }

    public synchronized Profile get(String lensId) {
        if (lensId != null) {
            Profile found = profiles.get(lensId.trim());
            if (found != null) {
                return found;
            }
        }
        return fallback;
    }

    public synchronized int size() {
        return profiles.size();
    }
}
