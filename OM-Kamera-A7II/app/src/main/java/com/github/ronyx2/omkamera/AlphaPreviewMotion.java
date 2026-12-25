package com.github.ronyx2.omkamera;

/** Estimates a translation shared by several regions of a processed preview. */
final class AlphaPreviewMotion {
    private static final int SEARCH = 6;
    private static final int HALF_PATCH = 8;
    private static final int SAMPLE_STEP = 2;
    private static final int SAMPLES = 81;
    private static final int[][] CENTERS = {{1, 1}, {3, 1}, {2, 2}, {1, 3}, {3, 3}};

    final int dx;
    final int dy;

    final boolean localMotion;

    private AlphaPreviewMotion(int dx, int dy) {
        this(dx, dy, false);
    }

    private AlphaPreviewMotion(int dx, int dy, boolean localMotion) {
        this.dx = dx;
        this.dy = dy;
        this.localMotion = localMotion;
    }

    boolean moving() {
        return localMotion || dx * dx + dy * dy >= 4;
    }

    static AlphaPreviewMotion measure(int[] before, int[] after, int width, int height) {
        int minSize = 4 * (HALF_PATCH + SEARCH + 1);
        if (before == null || after == null || width < minSize || height < minSize
                || (long) width * height != before.length || before.length != after.length) {
            return null;
        }
        AlphaPreviewMotion[] matches = new AlphaPreviewMotion[CENTERS.length];
        int[] samples = new int[SAMPLES];
        for (int i = 0; i < CENTERS.length; i++) {
            int cx = (int) ((long) width * CENTERS[i][0] / 4);
            int cy = (int) ((long) height * CENTERS[i][1] / 4);
            matches[i] = match(before, after, width, cx, cy, samples);
        }
        for (int i = 0; i < matches.length; i++) {
            if (i == 2) continue;
            AlphaPreviewMotion reference = matches[i];
            if (reference == null) {
                continue;
            }
            int count = 0;
            int totalX = 0;
            int totalY = 0;
            for (int j = 0; j < matches.length; j++) {
                if (j == 2) continue;
                AlphaPreviewMotion match = matches[j];
                if (match != null && Math.abs(match.dx - reference.dx) <= 1
                        && Math.abs(match.dy - reference.dy) <= 1) {
                    count++;
                    totalX += match.dx;
                    totalY += match.dy;
                }
            }
            if (count >= 3) {
                int x = Math.round((float) totalX / count);
                int y = Math.round((float) totalY / count);
                AlphaPreviewMotion center = matches[2];
                boolean local = center != null && Math.hypot(center.dx - x, center.dy - y) >= 2;
                return new AlphaPreviewMotion(x, y, local);
            }
        }
        return null;
    }

    private static AlphaPreviewMotion match(int[] before, int[] after, int width, int cx, int cy, int[] samples) {
        int n = 0;
        for (int y = cy - HALF_PATCH; y <= cy + HALF_PATCH; y += SAMPLE_STEP) {
            for (int x = cx - HALF_PATCH; x <= cx + HALF_PATCH; x += SAMPLE_STEP) {
                samples[n++] = AlphaLimits.luma(before[y * width + x]);
            }
        }
        int best = Integer.MAX_VALUE;
        int second = Integer.MAX_VALUE;
        int bestX = 0;
        int bestY = 0;
        for (int dy = -SEARCH; dy <= SEARCH; dy++) {
            for (int dx = -SEARCH; dx <= SEARCH; dx++) {
                int sum = 0;
                int squares = 0;
                n = 0;
                for (int y = cy - HALF_PATCH + dy; y <= cy + HALF_PATCH + dy; y += SAMPLE_STEP) {
                    for (int x = cx - HALF_PATCH + dx; x <= cx + HALF_PATCH + dx; x += SAMPLE_STEP) {
                        int delta = AlphaLimits.luma(after[y * width + x]) - samples[n++];
                        sum += delta;
                        squares += delta * delta;
                    }
                }
                // Subtract the mean difference to discount an approximately uniform brightness shift.
                int error = squares * n - sum * sum;
                if (error < best) {
                    second = best;
                    best = error;
                    bestX = dx;
                    bestY = dy;
                } else if (error < second) {
                    second = error;
                }
            }
        }
        if (Math.abs(bestX) == SEARCH || Math.abs(bestY) == SEARCH
                || best > 64 * SAMPLES * SAMPLES || second - best < 16 * SAMPLES * SAMPLES) {
            return null;
        }
        return new AlphaPreviewMotion(bestX, bestY);
    }

    /** Uses exposure feedback and a conservative rule of thumb in preview assist mode. */
    static String shutterAdvice(AlphaPreviewMotion motion, double focal, double exposure) {
        boolean moving = motion != null && motion.moving();
        boolean knownFocal = focal > 0 && !Double.isInfinite(focal);
        if (!(exposure > 0) || Double.isInfinite(exposure) || (!knownFocal && !moving)) {
            return "";
        }
        int floor = AlphaCapturePlan.shutterFloor(focal, -1, moving);
        if (exposure <= 1.0 / floor) {
            return "";
        }
        return (moving ? (motion.localMotion ? "Center moving relative to background" : "Preview motion") : "Handheld estimate") + " · try 1/" + floor + " or faster";
    }
}
