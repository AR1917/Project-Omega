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
}
