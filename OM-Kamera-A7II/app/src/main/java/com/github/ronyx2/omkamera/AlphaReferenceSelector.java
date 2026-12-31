package com.github.ronyx2.omkamera;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * M001 (OMG-HH-0001..0010): Multi-criteria reference-frame selector for handheld bursts.
 * Extends AlphaRawStackQuality with noise-normalized sharpness, multi-frequency edge contrast,
 * shake-vs-defocus anisotropy, saturation/occlusion exclusion, subject ROI priority,
 * border retention, duplicate detection, tie-breaking, and ranked reason codes.
 * Host-testable with zero Android dependencies.
 */
public final class AlphaReferenceSelector {
    static final int SIDE = 6;
    static final int TILE = SIDE * SIDE;
    public static final int DEFAULT_SAT_THRESHOLD = 1000;
    public static final double DEFAULT_MAX_ANISOTROPY = 2.2;
    public static final double DEFAULT_MIN_COVERAGE = 0.50;
    public static final double DEFAULT_MAX_SAT_FRACTION = 0.35;

    public static final class Candidate {
        public final int index;
        public final int sequenceIndex;
        public final String sourceHash;
        public final int[] samples;
        public final double noiseSigma;
        public final double motionConsistency;
        public final double exposureError;

        public Candidate(int index, int sequenceIndex, String sourceHash, int[] samples,
                         double noiseSigma, double motionConsistency, double exposureError) {
            this.index = index;
            this.sequenceIndex = sequenceIndex;
            this.sourceHash = sourceHash;
            this.samples = samples;
            this.noiseSigma = noiseSigma;
            this.motionConsistency = motionConsistency;
            this.exposureError = exposureError;
        }
    }

    public static final class Config {
        public final int grid;
        public final int roiRow;
        public final int roiCol;
        public final int satThreshold;
        public final double maxAnisotropy;
        public final double minCoverage;
        public final double maxSatFraction;
        public final int manualOverrideIndex;

        public Config(int grid, int roiRow, int roiCol, int satThreshold,
                      double maxAnisotropy, double minCoverage, double maxSatFraction,
                      int manualOverrideIndex) {
            this.grid = grid;
            this.roiRow = roiRow;
            this.roiCol = roiCol;
            this.satThreshold = satThreshold;
            this.maxAnisotropy = maxAnisotropy;
            this.minCoverage = minCoverage;
            this.maxSatFraction = maxSatFraction;
            this.manualOverrideIndex = manualOverrideIndex;
        }

        public static Config defaults() {
            return new Config(AlphaRawStackQuality.GRID, -1, -1,
                    DEFAULT_SAT_THRESHOLD, DEFAULT_MAX_ANISOTROPY,
                    DEFAULT_MIN_COVERAGE, DEFAULT_MAX_SAT_FRACTION, -1);
        }
    }

    public static final class RankedAnchor {
        public final int index;
        public final boolean accepted;
        public final double score;
        public final double noiseNormalizedSharpness;
        public final double anisotropy;
        public final double saturatedFraction;
        public final double coverage;
        public final double borderRetention;
        public final String reason;

        RankedAnchor(int index, boolean accepted, double score,
                     double noiseNormalizedSharpness, double anisotropy,
                     double saturatedFraction, double coverage,
                     double borderRetention, String reason) {
            this.index = index;
            this.accepted = accepted;
            this.score = score;
            this.noiseNormalizedSharpness = noiseNormalizedSharpness;
            this.anisotropy = anisotropy;
            this.saturatedFraction = saturatedFraction;
            this.coverage = coverage;
            this.borderRetention = borderRetention;
            this.reason = reason;
        }
    }

    public static final class SelectionResult {
        public final int chosenIndex;
        public final boolean manualOverrideApplied;
        public final List<RankedAnchor> ranked;

        SelectionResult(int chosenIndex, boolean manualOverrideApplied, List<RankedAnchor> ranked) {
            this.chosenIndex = chosenIndex;
            this.manualOverrideApplied = manualOverrideApplied;
            this.ranked = ranked;
        }
    }

    private AlphaReferenceSelector() {
    }

    /** OMG-HH-0001: Noise-normalized sharpness score from raw samples and noise sigma. */
    public static double noiseNormalizedSharpness(int[] values, double noiseSigma) {
        if (values == null || values.length == 0 || values.length % TILE != 0) {
            return 0.0;
        }
        double raw = AlphaRawDetail.score(values);
        double floor = (Double.isFinite(noiseSigma) && noiseSigma > 0.0) ? noiseSigma : 1.0;
        return raw / Math.max(1.0, floor);
    }

    /** OMG-HH-0002: Multi-frequency edge contrast across 1-sample and 2-sample strides inside a tile. */
    public static double multiFreqTileScore(int[] values, int tile, int satThreshold) {
        if (values == null || tile < 0 || (tile + 1) * TILE > values.length) {
            return 0.0;
        }
        int base = tile * TILE;
        int satCount = 0;
        double fine = 0.0;
        double mid = 0.0;
        int fineN = 0;
        int midN = 0;
        for (int r = 0; r < SIDE; r++) {
            for (int c = 0; c < SIDE; c++) {
                int v = values[base + r * SIDE + c];
                if (v >= satThreshold) {
                    satCount++;
                    continue;
                }
                if (c + 1 < SIDE && values[base + r * SIDE + c + 1] < satThreshold) {
                    fine += Math.abs(values[base + r * SIDE + c + 1] - v);
                    fineN++;
                }
                if (r + 1 < SIDE && values[base + (r + 1) * SIDE + c] < satThreshold) {
                    fine += Math.abs(values[base + (r + 1) * SIDE + c] - v);
                    fineN++;
                }
                if (c + 2 < SIDE && values[base + r * SIDE + c + 2] < satThreshold) {
                    mid += Math.abs(values[base + r * SIDE + c + 2] - v);
                    midN++;
                }
                if (r + 2 < SIDE && values[base + (r + 2) * SIDE + c] < satThreshold) {
                    mid += Math.abs(values[base + (r + 2) * SIDE + c] - v);
                    midN++;
                }
            }
        }
        if (satCount * 3 > TILE) {
            return 0.0;
        }
        double fAvg = fineN > 0 ? fine / fineN : 0.0;
        double mAvg = midN > 0 ? mid / midN : 0.0;
        return 0.65 * fAvg + 0.35 * mAvg;
    }

    /** OMG-HH-0003: Directional shake vs isotropic defocus via gradient orientation ratio >= 1.0. */
    public static double orientationAnisotropy(int[] values, int satThreshold) {
        if (values == null || values.length == 0 || values.length % TILE != 0) {
            return 1.0;
        }
        double gxSum = 0.0;
        double gySum = 0.0;
        for (int tile = 0; tile < values.length; tile += TILE) {
            for (int r = 0; r < SIDE; r++) {
                for (int c = 0; c < SIDE; c++) {
                    int idx = tile + r * SIDE + c;
                    int v = values[idx];
                    if (v >= satThreshold) {
                        continue;
                    }
                    if (c + 1 < SIDE && values[idx + 1] < satThreshold) {
                        gxSum += Math.abs(values[idx + 1] - v);
                    }
                    if (r + 1 < SIDE && values[idx + SIDE] < satThreshold) {
                        gySum += Math.abs(values[idx + SIDE] - v);
                    }
                }
            }
        }
        double lo = Math.min(gxSum, gySum);
        double hi = Math.max(gxSum, gySum);
        if (hi < 1e-6) {
            return 1.0;
        }
        return lo < 1e-6 ? 100.0 : hi / lo;
    }

    /** OMG-HH-0004: Fraction of saturated samples >= satThreshold. */
    public static double saturatedFraction(int[] values, int satThreshold) {
        if (values == null || values.length == 0) {
            return 1.0;
        }
        int sat = 0;
        for (int v : values) {
            if (v >= satThreshold) {
                sat++;
            }
        }
        return (double) sat / values.length;
    }

    /** OMG-HH-0005: Fraction of tiles with usable (non-occluded, non-clipped) signal. */
    public static double usableCoverage(int[] values, int satThreshold) {
        if (values == null || values.length == 0 || values.length % TILE != 0) {
            return 0.0;
        }
        int tiles = values.length / TILE;
        int usable = 0;
        for (int t = 0; t < tiles; t++) {
            int ok = 0;
            int base = t * TILE;
            for (int i = 0; i < TILE; i++) {
                int v = values[base + i];
                if (v > 0 && v < satThreshold) {
                    ok++;
                }
            }
            if (ok * 2 >= TILE) {
                usable++;
            }
        }
        return (double) usable / tiles;
    }

    /** OMG-HH-0006: Subject ROI priority weight. */
    public static double roiWeight(int tile, int grid, int roiRow, int roiCol) {
        if (roiRow < 0 || roiCol < 0 || grid <= 0 || tile >= grid * grid) {
            return 1.0;
        }
        int r = tile / grid;
        int c = tile % grid;
        int dist = Math.abs(r - roiRow) + Math.abs(c - roiCol);
        if (dist == 0) {
            return 3.0;
        }
        if (dist == 1) {
            return 1.8;
        }
        return 0.8;
    }

    /** OMG-HH-0007: Border tile retention fraction against intended framing. */
    public static double borderRetention(int[] values, int grid, int satThreshold) {
        if (values == null || grid <= 0 || values.length < grid * grid * TILE) {
            return 0.0;
        }
        int total = 0;
        int ok = 0;
        for (int r = 0; r < grid; r++) {
            for (int c = 0; c < grid; c++) {
                if (r != 0 && r != grid - 1 && c != 0 && c != grid - 1) {
                    continue;
                }
                total++;
                int base = (r * grid + c) * TILE;
                int good = 0;
                for (int i = 0; i < TILE; i++) {
                    int v = values[base + i];
                    if (v > 0 && v < satThreshold) {
                        good++;
                    }
                }
                if (good * 2 >= TILE) {
                    ok++;
                }
            }
        }
        return total > 0 ? (double) ok / total : 0.0;
    }

    /** OMG-HH-0008..0010: Rank burst frames with duplicate rejection, tie-breaking, and override. */
    public static SelectionResult select(Candidate[] candidates, Config cfg) {
        if (candidates == null || candidates.length == 0) {
            throw new IllegalArgumentException("At least one candidate frame required");
        }
        Config c = cfg == null ? Config.defaults() : cfg;
        Set<String> seenHashes = new HashSet<String>();
        Set<Integer> seenSeq = new HashSet<Integer>();
        List<RankedAnchor> anchors = new ArrayList<RankedAnchor>(candidates.length);

        for (Candidate cand : candidates) {
            if (cand == null) {
                continue;
            }
            if (cand.sourceHash != null && cand.sourceHash.length() > 0 && !seenHashes.add(cand.sourceHash)) {
                anchors.add(new RankedAnchor(cand.index, false, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, "duplicate_hash"));
                continue;
            }
            if (!seenSeq.add(cand.sequenceIndex)) {
                anchors.add(new RankedAnchor(cand.index, false, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, "duplicate_sequence"));
                continue;
            }
            double satFrac = saturatedFraction(cand.samples, c.satThreshold);
            double coverage = usableCoverage(cand.samples, c.satThreshold);
            double border = borderRetention(cand.samples, c.grid, c.satThreshold);
            double normSharp = noiseNormalizedSharpness(cand.samples, cand.noiseSigma);
            double aniso = orientationAnisotropy(cand.samples, c.satThreshold);

            if (coverage < c.minCoverage) {
                anchors.add(new RankedAnchor(cand.index, false, 0.0, normSharp, aniso, satFrac, coverage, border, "severe_occlusion"));
                continue;
            }
            if (satFrac > c.maxSatFraction) {
                anchors.add(new RankedAnchor(cand.index, false, 0.0, normSharp, aniso, satFrac, coverage, border, "saturated"));
                continue;
            }
            if (normSharp <= 0.0) {
                anchors.add(new RankedAnchor(cand.index, false, 0.0, normSharp, aniso, satFrac, coverage, border, "insufficient_detail"));
                continue;
            }
            String reason = "accepted";
            double shakePenalty = 1.0;
            if (aniso > c.maxAnisotropy) {
                shakePenalty = 0.5;
                reason = "directional_shake_penalty";
            }

            int tiles = cand.samples.length / TILE;
            double weightedContrast = 0.0;
            double weightSum = 0.0;
            for (int t = 0; t < tiles; t++) {
                double w = roiWeight(t, c.grid, c.roiRow, c.roiCol);
                weightedContrast += w * multiFreqTileScore(cand.samples, t, c.satThreshold);
                weightSum += w;
            }
            double roiContrast = weightSum > 0.0 ? weightedContrast / weightSum : 0.0;
            double motion = Double.isFinite(cand.motionConsistency) ? Math.max(0.0, Math.min(1.0, cand.motionConsistency)) : 0.0;
            double expPenalty = Double.isFinite(cand.exposureError) ? Math.max(0.0, cand.exposureError) : 1.0;
            double score = (normSharp * 0.5 + roiContrast * 0.5)
                    * shakePenalty
                    * (0.7 + 0.3 * border)
                    * (0.85 + 0.15 * motion)
                    / (1.0 + 0.25 * expPenalty);

            anchors.add(new RankedAnchor(cand.index, true, score, normSharp, aniso, satFrac, coverage, border, reason));
        }

        java.util.Collections.sort(anchors, new Comparator<RankedAnchor>() {
            @Override
            public int compare(RankedAnchor a, RankedAnchor b) {
                if (a.accepted != b.accepted) {
                    return a.accepted ? -1 : 1;
                }
                int cmp = Double.compare(b.score, a.score);
                if (cmp != 0) {
                    return cmp;
                }
                return Integer.compare(a.index, b.index);
            }
        });

        boolean overrideApplied = false;
        int chosen = anchors.isEmpty() ? candidates[0].index : anchors.get(0).index;
        if (c.manualOverrideIndex >= 0) {
            for (RankedAnchor a : anchors) {
                if (a.index == c.manualOverrideIndex && a.accepted) {
                    chosen = a.index;
                    overrideApplied = true;
                    break;
                }
            }
        }
        return new SelectionResult(chosen, overrideApplied, anchors);
    }
}
