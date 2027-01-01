package com.github.ronyx2.omkamera;

/**
 * Bounded-memory, Bayer-phase-aware tiled RAW stacker for ILCE-7M2 RC1.
 * Operates on 16-bit unsigned CFA rows with reusable tile buffers and
 * explicit 16 MiB workspace admission via AlphaRcSessionManager.
 */
public final class AlphaRcTiledStacker {

    private AlphaRcTiledStacker() {}

    public static int[] stackBayerTiled(
            int[][] frames,
            int width,
            int height,
            int tileW,
            int tileH,
            int blackLevel,
            int whiteLevel,
            int motionThresholdDn,
            AlphaRcSessionManager session) {
        if (frames == null || frames.length < 2 || width <= 0 || height <= 0) {
            throw new IllegalArgumentException("Need >= 2 frames and positive dimensions");
        }
        if (tileW <= 0 || tileH <= 0 || (tileW & 1) != 0 || (tileH & 1) != 0) {
            throw new IllegalArgumentException("Tile dimensions must be positive even integers for Bayer parity");
        }
        long expectedLen = (long) width * (long) height;
        if (expectedLen > Integer.MAX_VALUE) {
            throw new IllegalArgumentException("Frame dimensions overflow");
        }
        for (int[] f : frames) {
            if (f == null || f.length != (int) expectedLen) {
                throw new IllegalArgumentException("Frame length mismatch");
            }
        }

        // Reusable tile accumulators: sum (long=8B) + count (int=4B) per tile pixel
        long tileBytes = (long) tileW * (long) tileH * 12L;
        if (session != null && !session.tryAllocateWorkspace(tileBytes)) {
            throw new IllegalStateException("Insufficient workspace budget for tile buffers");
        }

        try {
            int[] out = new int[(int) expectedLen];
            long[] sumBuf = new long[tileW * tileH];
            int[] cntBuf = new int[tileW * tileH];
            int[] ref = frames[0];

            for (int y0 = 0; y0 < height; y0 += tileH) {
                int th = Math.min(tileH, height - y0);
                for (int x0 = 0; x0 < width; x0 += tileW) {
                    int tw = Math.min(tileW, width - x0);
                    for (int ty = 0; ty < th; ty++) {
                        int rowOff = (y0 + ty) * width + x0;
                        int tOff = ty * tw;
                        for (int tx = 0; tx < tw; tx++) {
                            int rVal = ref[rowOff + tx];
                            sumBuf[tOff + tx] = rVal;
                            cntBuf[tOff + tx] = 1;
                        }
                    }

                    for (int fi = 1; fi < frames.length; fi++) {
                        int[] src = frames[fi];
                        for (int ty = 0; ty < th; ty++) {
                            int rowOff = (y0 + ty) * width + x0;
                            int tOff = ty * tw;
                            for (int tx = 0; tx < tw; tx++) {
                                int rVal = ref[rowOff + tx];
                                if (rVal >= whiteLevel || rVal <= blackLevel) {
                                    continue;
                                }
                                int sVal = src[rowOff + tx];
                                if (sVal >= whiteLevel) {
                                    continue;
                                }
                                if (Math.abs(sVal - rVal) <= motionThresholdDn) {
                                    sumBuf[tOff + tx] += sVal;
                                    cntBuf[tOff + tx] += 1;
                                }
                            }
                        }
                    }

                    for (int ty = 0; ty < th; ty++) {
                        int rowOff = (y0 + ty) * width + x0;
                        int tOff = ty * tw;
                        for (int tx = 0; tx < tw; tx++) {
                            int idx = rowOff + tx;
                            int rVal = ref[idx];
                            if (rVal >= whiteLevel) {
                                out[idx] = rVal; // preserve saturated reference
                            } else {
                                int c = cntBuf[tOff + tx];
                                out[idx] = (int) ((sumBuf[tOff + tx] + (c / 2)) / c);
                            }
                        }
                    }
                }
            }
            return out;
        } finally {
            if (session != null) {
                session.releaseWorkspace(tileBytes);
            }
        }
    }

    /** Pathway D: Estimate even-pixel (Bayer-preserving) shift (dy, dx) directly from pixels. */
    public static int[] estimateShiftEvenAligned(int[] ref, int[] src, int width, int height, int maxEvenShift) {
        int margin = Math.max(4, maxEvenShift);
        int y0 = margin, y1 = height - margin;
        int x0 = margin, x1 = width - margin;
        if (y1 <= y0 || x1 <= x0) {
            return new int[]{0, 0};
        }
        long bestSad = Long.MAX_VALUE;
        int bestDy = 0, bestDx = 0;
        for (int dy = -maxEvenShift; dy <= maxEvenShift; dy += 2) {
            for (int dx = -maxEvenShift; dx <= maxEvenShift; dx += 2) {
                long sad = 0L;
                for (int y = y0; y < y1; y += 2) {
                    int rRow = y * width;
                    int sRow = (y + dy) * width + dx;
                    for (int x = x0; x < x1; x += 2) {
                        sad += Math.abs(ref[rRow + x] - src[sRow + x]);
                    }
                }
                if (sad < bestSad) {
                    bestSad = sad;
                    bestDy = dy;
                    bestDx = dx;
                }
            }
        }
        return new int[]{bestDy, bestDx};
    }

    /** Pathway C+D: End-to-end pixel-estimated alignment + Bayer-aware tiled fusion. */
    public static int[] alignAndStackBayerTiled(
            int[][] frames,
            int width,
            int height,
            int tileW,
            int tileH,
            int blackLevel,
            int whiteLevel,
            int motionThresholdDn,
            int maxEvenShift,
            AlphaRcSessionManager session) {
        int[][] aligned = new int[frames.length][];
        aligned[0] = frames[0];
        for (int fi = 1; fi < frames.length; fi++) {
            int[] shift = estimateShiftEvenAligned(frames[0], frames[fi], width, height, maxEvenShift);
            int dy = shift[0], dx = shift[1];
            int[] warped = new int[width * height];
            for (int y = 0; y < height; y++) {
                int sy = Math.max(0, Math.min(height - 1, y + dy));
                for (int x = 0; x < width; x++) {
                    int sx = Math.max(0, Math.min(width - 1, x + dx));
                    warped[y * width + x] = frames[fi][sy * width + sx];
                }
            }
            aligned[fi] = warped;
        }
        return stackBayerTiled(aligned, width, height, tileW, tileH, blackLevel, whiteLevel, motionThresholdDn, session);
    }

    /** Task 2: Streaming tile reader & writer interfaces (zero full-frame allocations). */
    public interface TileReader {
        void readTile(int frameIdx, int x0, int y0, int w, int h, int[] dst);
    }

    public interface TileWriter {
        void writeTile(int x0, int y0, int w, int h, int[] src);
    }

    /** Task 3: Coarse-to-fine even-pixel (Bayer-preserving) shift + confidence [0..1]. */

    private static void checkCancelled() {
        if (Thread.currentThread().isInterrupted()) {
            throw new java.util.concurrent.CancellationException(
                    "RAW processing cancelled");
        }
    }

    private static double correlation(
            int[] ref, int[] src,
            int pw, int ph, int sw,
            int margin, int dy, int dx,
            int stride) {

        double ar = 0.0, as = 0.0;
        double rr = 0.0, ss = 0.0, rs = 0.0;
        int n = 0;

        for (int y = 0; y < ph; y += stride) {
            int r = y * pw;
            int q = (y + margin + dy) * sw + margin + dx;

            for (int x = 0; x < pw; x += stride) {
                double a = ref[r + x];
                double b = src[q + x];

                ar += a;
                as += b;
                rr += a * a;
                ss += b * b;
                rs += a * b;
                n++;
            }
        }

        if (n < 16) return -1.0;

        double vr = rr - ar * ar / n;
        double vs = ss - as * as / n;

        if (vr < n * 16.0 || vs < n * 16.0) {
            return -1.0;
        }

        double c = (rs - ar * as / n)
                / Math.sqrt(vr * vs);

        return Math.max(-1.0, Math.min(1.0, c));
    }

    public static double[] estimateMultiscaleEvenShift(
            TileReader reader, int width, int height,
            int frameIdx, int maxEvenShift) {

        if (reader == null || frameIdx < 1
                || maxEvenShift < 0 || maxEvenShift > 64
                || (maxEvenShift & 1) != 0) {
            throw new IllegalArgumentException(
                    "Invalid registration parameters");
        }

        int pw = Math.min(128, width - 2 * maxEvenShift) & ~1;
        int ph = Math.min(128, height - 2 * maxEvenShift) & ~1;

        if (pw < 16 || ph < 16) {
            return new double[]{0.0, 0.0, 0.0};
        }

        int cx = ((width - pw) / 2) & ~1;
        int cy = ((height - ph) / 2) & ~1;

        int sw = pw + 2 * maxEvenShift;
        int sh = ph + 2 * maxEvenShift;

        int[] ref = new int[pw * ph];
        int[] src = new int[sw * sh];

        checkCancelled();

        reader.readTile(0, cx, cy, pw, ph, ref);
        reader.readTile(frameIdx,
                cx - maxEvenShift,
                cy - maxEvenShift,
                sw, sh, src);

        int bestY = 0, bestX = 0;
        double best = -2.0;

        // Coarse sampling, retaining even Bayer displacement.
        for (int dy = -maxEvenShift;
                dy <= maxEvenShift; dy += 2) {

            checkCancelled();

            for (int dx = -maxEvenShift;
                    dx <= maxEvenShift; dx += 2) {

                double score = correlation(
                        ref, src, pw, ph, sw,
                        maxEvenShift, dy, dx, 4);

                if (score > best) {
                    best = score;
                    bestY = dy;
                    bestX = dx;
                }
            }
        }

        // Refine the strongest coarse candidate.
        int coarseY = bestY;
        int coarseX = bestX;
        best = -2.0;

        for (int dy = Math.max(-maxEvenShift, coarseY - 4);
                dy <= Math.min(maxEvenShift, coarseY + 4);
                dy += 2) {

            checkCancelled();

            for (int dx = Math.max(-maxEvenShift, coarseX - 4);
                    dx <= Math.min(maxEvenShift, coarseX + 4);
                    dx += 2) {

                double score = correlation(
                        ref, src, pw, ph, sw,
                        maxEvenShift, dy, dx, 2);

                if (score > best) {
                    best = score;
                    bestY = dy;
                    bestX = dx;
                }
            }
        }

        if (best < 0.65) {
            return new double[]{0.0, 0.0, 0.0};
        }

        // Detect competing distant registration peaks.
        double alternative = -1.0;

        for (int dy = -maxEvenShift;
                dy <= maxEvenShift; dy += 2) {

            checkCancelled();

            for (int dx = -maxEvenShift;
                    dx <= maxEvenShift; dx += 2) {

                if (Math.abs(dy - bestY) <= 2
                        && Math.abs(dx - bestX) <= 2) {
                    continue;
                }

                alternative = Math.max(
                        alternative,
                        correlation(ref, src, pw, ph, sw,
                                maxEvenShift, dy, dx, 2));
            }
        }

        if (alternative >= best - 0.015) {
            return new double[]{0.0, 0.0, 0.0};
        }

        double confidence = Math.max(
                0.0, Math.min(1.0, best));

        return new double[]{bestY, bestX, confidence};
    }

    /** Task 2+3: Bounded-memory streaming alignment and Bayer-aware fusion (no full-frame arrays). */
    public static void streamAlignAndStackBayer(
            TileReader reader,
            TileWriter writer,
            int frameCount,
            int width,
            int height,
            int tileW,
            int tileH,
            int blackLevel,
            int whiteLevel,
            int motionThresholdDn,
            int maxEvenShift,
            double minConfidence,
            AlphaRcSessionManager session) {
        if (reader == null || writer == null || session == null
                || frameCount < 2 || frameCount > 5
                || width <= 0 || height <= 0
                || width > 32768 || height > 32768
                || tileW <= 0 || tileH <= 0
                || tileW > 1024 || tileH > 1024
                || (tileW & 1) != 0 || (tileH & 1) != 0
                || maxEvenShift < 0 || maxEvenShift > 64
                || (maxEvenShift & 1) != 0
                || blackLevel < 0 || whiteLevel > 65535
                || whiteLevel <= blackLevel
                || motionThresholdDn < 0 || motionThresholdDn > 65535
                || Double.isNaN(minConfidence)
                || minConfidence < 0.0 || minConfidence > 1.0) {
            throw new IllegalArgumentException("Invalid streaming parameters");
        }

        long tilePixels = (long) tileW * tileH;
        long registrationBytes =
                4L * (128L * 128L
                + (128L + 2L * maxEvenShift)
                * (128L + 2L * maxEvenShift));

        // Includes tile payloads, registration arrays and
        // a conservative allowance for array/object overhead.
        long tileBytes = tilePixels * 24L
                + registrationBytes + 4096L;
        if (session != null && !session.tryAllocateWorkspace(tileBytes)) {
            throw new IllegalStateException("Insufficient workspace budget");
        }
        try {
            int[] dy = new int[frameCount];
            int[] dx = new int[frameCount];
            boolean[] accepted = new boolean[frameCount];
            accepted[0] = true;
            for (int fi = 1; fi < frameCount; fi++) {
                double[] est = estimateMultiscaleEvenShift(reader, width, height, fi, maxEvenShift);
                if (est[2] > 0.0 && est[2] >= minConfidence) {
                    dy[fi] = (int) est[0];
                    dx[fi] = (int) est[1];
                    accepted[fi] = true;
                }
            }
            int[] refTile = new int[tileW * tileH];
            int[] srcTile = new int[tileW * tileH];
            long[] sumBuf = new long[tileW * tileH];
            int[] cntBuf = new int[tileW * tileH];
            int[] outTile = new int[tileW * tileH];

            for (int y0 = 0; y0 < height; y0 += tileH) {
                checkCancelled();
                int th = Math.min(tileH, height - y0);
                for (int x0 = 0; x0 < width; x0 += tileW) {
                    int tw = Math.min(tileW, width - x0);
                    reader.readTile(0, x0, y0, tw, th, refTile);
                    for (int i = 0; i < tw * th; i++) {
                        sumBuf[i] = refTile[i];
                        cntBuf[i] = 1;
                    }
                    for (int fi = 1; fi < frameCount; fi++) {
                        if (!accepted[fi]) continue;
                        int sx0 = x0 + dx[fi];
                        int sy0 = y0 + dy[fi];
                        if (sx0 < 0 || sy0 < 0 || sx0 + tw > width || sy0 + th > height) {
                            continue; // do not clamp out-of-bounds into wrong Bayer phase
                        }
                        reader.readTile(fi, sx0, sy0, tw, th, srcTile);
                        for (int i = 0; i < tw * th; i++) {
                            int rVal = refTile[i];
                            if (rVal >= whiteLevel || rVal <= blackLevel) continue;
                            int sVal = srcTile[i];
                            if (sVal < whiteLevel && Math.abs(sVal - rVal) <= motionThresholdDn) {
                                sumBuf[i] += sVal;
                                cntBuf[i] += 1;
                            }
                        }
                    }
                    for (int i = 0; i < tw * th; i++) {
                        int rVal = refTile[i];
                        outTile[i] = (rVal >= whiteLevel) ? rVal : (int) ((sumBuf[i] + (cntBuf[i] / 2)) / cntBuf[i]);
                    }
                    checkCancelled();
                    writer.writeTile(x0, y0, tw, th, outTile);
                }
            }
        } finally {
            if (session != null) {
                session.releaseWorkspace(tileBytes);
            }
        }
    }
}
