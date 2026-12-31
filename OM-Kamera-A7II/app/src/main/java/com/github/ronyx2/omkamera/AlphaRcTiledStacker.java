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
}
