package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * M002 (OMG-HH-0011..0020): Adaptive burst capture scheduler, resource admission,
 * monotonic gap detection, retry gating, and ordered manifest committer.
 * Host-testable with zero Android dependencies.
 */
public final class AlphaBurstScheduler {
    public static final int[] SUPPORTED_PROFILES = new int[] { 3, 5, 8, 16, 32 };
    public static final long DEFAULT_MAX_BURST_MS = 15000L;
    public static final long DEFAULT_MAX_CADENCE_MS = 4000L;
    public static final double DEFAULT_MIN_DETAIL_GAIN = 0.015;

    public static final class Readback {
        public final String iso;
        public final int aperture;
        public final double shutterSec;
        public final float focalMm;
        public final int focusStep;
        public final long monotonicMs;

        public Readback(String iso, int aperture, double shutterSec, float focalMm,
                        int focusStep, long monotonicMs) {
            this.iso = iso;
            this.aperture = aperture;
            this.shutterSec = shutterSec;
            this.focalMm = focalMm;
            this.focusStep = focusStep;
            this.monotonicMs = monotonicMs;
        }

        public boolean matches(Readback other, double shutterRelTol) {
            if (other == null || iso == null || !iso.equals(other.iso)) {
                return false;
            }
            if (aperture != other.aperture || focusStep != other.focusStep) {
                return false;
            }
            if (!Double.isFinite(shutterSec) || !Double.isFinite(other.shutterSec)
                    || shutterSec <= 0.0 || other.shutterSec <= 0.0) {
                return false;
            }
            if (Math.abs(shutterSec - other.shutterSec) > shutterSec * Math.max(0.0, shutterRelTol)) {
                return false;
            }
            return Float.isFinite(focalMm) && Float.isFinite(other.focalMm)
                    && Math.abs(focalMm - other.focalMm) < 0.01f;
        }
    }

    public static final class ManifestEntry {
        public final int sequenceIndex;
        public final String filename;
        public final String sha256;
        public final long closedMonotonicMs;
        public final Readback readback;

        public ManifestEntry(int sequenceIndex, String filename, String sha256,
                             long closedMonotonicMs, Readback readback) {
            this.sequenceIndex = sequenceIndex;
            this.filename = filename;
            this.sha256 = sha256;
            this.closedMonotonicMs = closedMonotonicMs;
            this.readback = readback;
        }
    }

    public static final class Manifest {
        private final List<ManifestEntry> entries = new ArrayList<ManifestEntry>();

        public synchronized void recordConfirmedClose(int sequenceIndex, String filename, String sha256,
                                                        long closedMonotonicMs, Readback readback) {
            if (filename == null || filename.trim().isEmpty() || sha256 == null || sha256.trim().isEmpty()) {
                throw new IllegalArgumentException("filename and sha256 required after file close");
            }
            if (!entries.isEmpty()) {
                ManifestEntry prev = entries.get(entries.size() - 1);
                if (sequenceIndex <= prev.sequenceIndex) {
                    throw new IllegalArgumentException("Manifest sequenceIndex must be strictly increasing");
                }
            }
            entries.add(new ManifestEntry(sequenceIndex, filename, sha256, closedMonotonicMs, readback));
        }

        public synchronized List<ManifestEntry> entries() {
            return Collections.unmodifiableList(new ArrayList<ManifestEntry>(entries));
        }

        private static String esc(String s) {
            if (s == null) {
                return "";
            }
            return s.replace("\\", "\\\\").replace("\"", "\\\"")
                    .replace("\r", " ").replace("\n", " ");
        }

        public synchronized String toJson() {
            StringBuilder sb = new StringBuilder();
            sb.append("{\"schema\":1,\"frames\":[");
            for (int i = 0; i < entries.size(); i++) {
                if (i > 0) {
                    sb.append(',');
                }
                ManifestEntry e = entries.get(i);
                sb.append("{\"seq\":").append(e.sequenceIndex)
                        .append(",\"file\":\"").append(esc(e.filename))
                        .append("\",\"sha256\":\"").append(esc(e.sha256))
                        .append("\",\"closed_ms\":").append(e.closedMonotonicMs);
                if (e.readback != null) {
                    sb.append(",\"iso\":\"").append(esc(e.readback.iso))
                            .append("\",\"aperture\":").append(e.readback.aperture)
                            .append(",\"shutter_s\":").append(e.readback.shutterSec)
                            .append(",\"focal_mm\":").append(e.readback.focalMm)
                            .append(",\"focus_step\":").append(e.readback.focusStep);
                }
                sb.append('}');
            }
            sb.append("]}");
            return sb.toString();
        }

        public void commitAtomic(File destination, long headroomBytes) throws IOException {
            byte[] payload = toJson().getBytes(StandardCharsets.UTF_8);
            AlphaSafeWrite.writeAtomic(destination, payload, headroomBytes);
        }
    }

    private AlphaBurstScheduler() {
    }

    /** OMG-HH-0011: True if frame count is a valid M002 burst profile (3/5/8/16/32). */
    public static boolean isSupportedProfile(int n) {
        for (int p : SUPPORTED_PROFILES) {
            if (p == n) {
                return true;
            }
        }
        return false;
    }

    /** OMG-HH-0011 / OMG-HH-0018: Clamp requested profile to API limit, storage, and battery reserve. */
    public static int admissibleCount(int requested, int apiMaxFrames, long freeBytes,
                                      long bytesPerFrame, int batteryMv) {
        if (requested <= 0 || apiMaxFrames <= 0 || freeBytes < 0L || bytesPerFrame <= 0L || batteryMv < 0) {
            return 0;
        }
        if (batteryMv > 0 && batteryMv < AlphaBurstReadiness.DEFAULT_MIN_BATTERY_MV) {
            return Math.min(3, Math.min(requested, apiMaxFrames));
        }
        long usable = Math.max(0L, freeBytes - AlphaBurstReadiness.DEFAULT_SAFETY_MARGIN_BYTES);
        int storageCap = (int) Math.min(Integer.MAX_VALUE, usable / bytesPerFrame);
        int limit = Math.min(Math.min(requested, apiMaxFrames), storageCap);
        int best = 0;
        for (int p : SUPPORTED_PROFILES) {
            if (p <= limit) {
                best = p;
            }
        }
        return best;
    }

    /** OMG-HH-0012: Stop capturing when incremental confidence-weighted detail gain plateaus. */
    public static boolean shouldStopForPlateau(double prevDetail, double currDetail, double minGainFraction) {
        if (!Double.isFinite(prevDetail) || !Double.isFinite(currDetail)
                || !Double.isFinite(minGainFraction) || prevDetail <= 0.0) {
            return false;
        }
        double relGain = (currDetail - prevDetail) / prevDetail;
        return relGain <= minGainFraction;
    }

    /** OMG-HH-0013: True if measured capture-to-write cadence is within budget. */
    public static boolean cadenceOk(long writeDurationMs, long maxCadenceMs) {
        return writeDurationMs >= 0L && maxCadenceMs > 0L && writeDurationMs <= maxCadenceMs;
    }

    /** OMG-HH-0014: True when hard maximum burst duration has been reached. */
    public static boolean budgetExceeded(long startMs, long nowMs, long maxBurstMs) {
        if (maxBurstMs <= 0L || nowMs < startMs) {
            return true;
        }
        return (nowMs - startMs) >= maxBurstMs;
    }

    /** OMG-HH-0015: Recommend shutter speed adapted to camera/scene motion and focal length. */
    public static double recommendedShutterSec(double currentShutterSec, double motionPxPerSec,
                                               double focalMm, double minShutterSec) {
        double safeMin = (Double.isFinite(minShutterSec) && minShutterSec > 0.0) ? minShutterSec : (1.0 / 8000.0);
        double reciprocal = (Double.isFinite(focalMm) && focalMm > 0.0) ? (1.0 / focalMm) : currentShutterSec;
        double base = (Double.isFinite(currentShutterSec) && currentShutterSec > 0.0)
                ? Math.min(currentShutterSec, reciprocal) : reciprocal;
        if (Double.isFinite(motionPxPerSec) && motionPxPerSec > 0.0) {
            double motionCap = 0.5 / motionPxPerSec;
            base = Math.min(base, motionCap);
        }
        return Math.max(safeMin, base);
    }

    /** OMG-HH-0017: Detect capture gaps or monotonic clock regression between consecutive frames. */
    public static boolean hasCaptureGap(long prevTimestampMs, long currTimestampMs, long maxExpectedGapMs) {
        if (maxExpectedGapMs <= 0L || currTimestampMs < prevTimestampMs) {
            return true;
        }
        return (currTimestampMs - prevTimestampMs) > maxExpectedGapMs;
    }

    /** OMG-HH-0019: True if a failed shot may be reacquired within retry, time, and motion budgets. */
    public static boolean canRetryShot(int retriesUsed, int maxRetries, long elapsedMs,
                                       long maxBurstMs, double motionPxPerSec, double maxMotionPxPerSec) {
        if (retriesUsed < 0 || maxRetries <= 0 || retriesUsed >= maxRetries) {
            return false;
        }
        if (elapsedMs < 0L || maxBurstMs <= 0L || elapsedMs >= maxBurstMs) {
            return false;
        }
        return Double.isFinite(motionPxPerSec) && Double.isFinite(maxMotionPxPerSec)
                && motionPxPerSec >= 0.0 && motionPxPerSec <= maxMotionPxPerSec;
    }
}
