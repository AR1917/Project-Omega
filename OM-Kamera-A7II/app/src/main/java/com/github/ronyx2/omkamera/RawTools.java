package com.github.ronyx2.omkamera;

import java.io.BufferedOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.List;
import java.util.zip.CRC32;
import java.util.zip.Deflater;

/**
 * Works on ARW sensor data without the camera's image processor, row by row so that a 24 MP
 * image fits into the app's 24 MB heap:
 * - DNG: the sensor data unchanged, with black/white level, white balance, colour matrix and
 *   the EXIF data incl. lens; for single files and for combinations of several files
 * - TIFF with 16 bits and PNG with 16 or 8 bits per channel: a simple, neutral development (bilinear demosaic,
 *   white balance as shot, camera matrix to sRGB, sRGB tone curve)
 * - Combinations of several ARW files: mean (noise reduction), sum, maximum (star trails)
 *   and focus stacking (per 2x2 block the sharpest file)
 * Pure Java, testable on a PC.
 */
public final class RawTools {

    private RawTools() {
    }

    /** Called per row; returns false to cancel */
    public interface Progress {
        boolean step(int done, int total);

        default void rejected(File file, String reason) {}
    }

    /** CFA rows of the full sensor width (RawFile.width) */
    public interface Rows {
        default byte[] mergePreview() { return null; }

        RawFile meta();

        void row(int y, int[] out) throws IOException;

        default int frameCount() { return 1; }

        default void trackMerge() {}

        default AlphaMergeReport.Result mergeResult() {
            return AlphaMergeReport.uniform(meta().width, meta().height, frameCount());
        }

        void close();
    }

    public static Rows single(final RawFile f) {
        return new Rows() {
            @Override
            public RawFile meta() {
                return f;
            }

            @Override
            public void row(int y, int[] out) throws IOException {
                f.readRow(y, out);
            }

            @Override
            public void close() {
                f.close();
            }
        };
    }

    // ---- colour data ----

    /** XYZ (D65) to camera matrices ×10000, from the public Adobe DNG data */
    static int[] colorMatrix(String model) {
        String m = model == null ? "" : model.toUpperCase(java.util.Locale.US);
        if (m.contains("ILCE-7RM2")) {
            return new int[]{6629, -1900, -483, -4618, 12349, 2550, -622, 1381, 6514};
        }
        if (m.contains("ILCE-7M2")) {
            return new int[]{5271, -712, -347, -6153, 13653, 2763, -1601, 2366, 7242};
        }
        // ILCE-6000 and fallback
        return new int[]{5991, -1456, -455, -4764, 12135, 2980, -707, 1425, 6701};
    }

    // ---- DNG ----

    public static void writeDng(File out, Rows src, TiffOut.Lens lens, String software, String originalName,
                                Progress p) throws IOException {
        RawFile m = src.meta();
        int w = m.width, h = m.height;
        TiffOut.Dir root = new TiffOut.Dir();
        root.longs(0x00fe, 0);
        root.longs(0x0100, w);
        root.longs(0x0101, h);
        root.shorts(0x0102, 16);
        root.shorts(0x0103, 1);
        root.shorts(0x0106, 32803);
        root.shorts(0x0115, 1);
        root.longs(0x0116, h);
        root.longs(0x0117, (long) w * h * 2);
        root.shorts(0x011c, 1);
        root.shorts(0x828d, 2, 2);
        root.bytes(0x828e, m.cfa[0], m.cfa[1], m.cfa[2], m.cfa[3]);
        root.bytes(50706, 1, 4, 0, 0);
        root.bytes(50707, 1, 1, 0, 0);
        root.ascii(50708, (m.make.length() > 0 ? capitalize(m.make) + " " : "") + m.model);
        root.bytes(50710, 0, 1, 2);
        root.shorts(50711, 1);
        root.shorts(50713, 2, 2);
        root.longs(50714, m.black[0], m.black[1], m.black[2], m.black[3]);
        root.longs(50717, m.white);
        root.longs(50719, m.cropX, m.cropY);
        root.longs(50720, m.cropW, m.cropH);
        int[] cm = colorMatrix(m.model);
        long[] nd = new long[18];
        for (int i = 0; i < 9; i++) {
            nd[i * 2] = cm[i] & 0xFFFFFFFFL;
            nd[i * 2 + 1] = 10000;
        }
        root.rationals(50721, true, nd);
        root.shorts(50778, 21);
        root.rationals(50728, false, Math.round(1e6 / m.wb[0]), 1000000, 1000000, 1000000,
                Math.round(1e6 / m.wb[2]), 1000000);
        if (originalName != null) {
            root.ascii(50827, originalName);
        }
        TiffOut.Dir exif = TiffOut.metadata(m, root, lens, software);
        TiffOut.lensInfo(root, exif);
        byte[] head = TiffOut.layout(root, 0x0111);

        OutputStream o = open(out);
        boolean ok = false;
        try {
            o.write(head);
            int[] row = new int[m.rawWidth];
            byte[] b = new byte[w * 2];
            boolean nat = nativeOn();
            long tRead = 0, tWrite = 0;
            for (int y = 0; y < h; y++) {
                long t0 = System.nanoTime();
                src.row(y, row);
                long t1 = System.nanoTime();
                if (nat) {
                    RawCore.pack16(row, w, b);
                } else {
                    for (int x = 0; x < w; x++) {
                        int v = row[x];
                        b[x * 2] = (byte) v;
                        b[x * 2 + 1] = (byte) (v >> 8);
                    }
                }
                o.write(b);
                tRead += t1 - t0;
                tWrite += System.nanoTime() - t1;
                if (p != null && !p.step(y + 1, h)) {
                    throw new IOException("abgebrochen");
                }
            }
            long t2 = System.nanoTime();
            o.close();
            o = null;
            timing = "lesen " + tRead / 1000000 + " ms, schreiben " + (tWrite + System.nanoTime() - t2) / 1000000 + " ms";
            ok = true;
        } finally {
            try { if (o != null) o.close(); }
            finally { if (!ok) out.delete(); }
        }
    }

    /** Time split of the last DNG: reading/decoding versus writing to the card */
    public static volatile String timing = "";

    private static String capitalize(String s) {
        String l = s.toLowerCase(java.util.Locale.US);
        return l.length() == 0 ? l : Character.toUpperCase(l.charAt(0)) + l.substring(1);
    }

    /** Reserve a fresh output. Never truncate an existing image or source RAW. */
    static OutputStream open(File out) throws IOException {
        File dir=out.getParentFile();
        if (dir!=null && !dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory())
            throw new IOException("Output directory unavailable");
        if (!out.createNewFile()) throw new IOException("Output already exists: "+out.getName());
        try { return new BufferedOutputStream(new FileOutputStream(out),256*1024); }
        catch (IOException e) { out.delete(); throw e; }
    }

    // ---- development to 16 bit RGB ----

    /** Receives developed bytes: TIFF rows (LE) or PNG rows with filter byte */
    public interface ByteSink {
        void write(byte[] b, int len) throws IOException;
    }

    static boolean nativeOn() {
        try {
            return RawCore.on();
        } catch (Throwable t) {
            return false;
        }
    }

    /**
     * Bilinear demosaic of the visible area, white balance as shot, camera matrix to sRGB, sRGB
     * curve. format 0: TIFF rows, 16 bit little endian; 1: PNG rows, 16 bit big endian with
     * filter Sub. Uses the native library (all cores) when it is loaded.
     */
    public static void develop(Rows src, int format, ByteSink sink, Progress p) throws IOException {
        develop(src, format, sink, p, false, null);
    }

    private static void develop(Rows src, int format, ByteSink sink, Progress p, boolean enhanced, AlphaLensCalibration optical) throws IOException {
        RawFile m = src.meta();
        int w = m.cropW, h = m.cropH, x0 = m.cropX, y0 = m.cropY;
        if (enhanced && (m.width < 2 || m.height < 2 || w < 1 || h < 1 || x0 < 0 || y0 < 0 || (long)x0+w > m.width || (long)y0+h > m.height || m.rawWidth < m.width || m.rawWidth > 8192 || m.width > 8192 || m.white <= m.black[0]))
            throw new IOException("Unsupported enhanced RAW geometry or calibration");
        int fullW = m.width;
        int[] scale = new int[3];
        for (int c = 0; c < 3; c++) {
            scale[c] = (int) Math.round(m.wb[c] * 65535.0 * 4096 / (m.white - m.black[0]));
        }
        float[] rc = rgbFromCam(colorMatrix(m.model));
        int[] mat = new int[9];
        for (int i = 0; i < 9; i++) {
            mat[i] = Math.round(rc[i] * 4096);
        }
        int[] gamma = srgbLut();
        int stride = format == 3 ? w * 3 : format == 2 ? 1 + w * 3 : format == 1 ? 1 + w * 6 : w * 6;

        if (!enhanced && nativeOn()) {
            final int B = 32;
            short[] lut = new short[65536];
            for (int i = 0; i < lut.length; i++) {
                lut[i] = (short) gamma[i];
            }
            int[] blk = {m.black[0], m.black[1], m.black[2], m.black[3]};
            int[] block = new int[(B + 2) * fullW];
            int[] raw = new int[m.rawWidth];
            byte[] out = new byte[B * stride];
            for (int y = 0; y < h; y += B) {
                int n = Math.min(B, h - y);
                for (int k = 0; k < n + 2; k++) {
                    int sy = Math.max(0, Math.min(m.height - 1, y0 + y - 1 + k));
                    src.row(sy, raw);
                    System.arraycopy(raw, 0, block, k * fullW, fullW);
                }
                int err = RawCore.develop(block, n, fullW, x0, w, y0 + y, m.cfa, blk, scale, mat, lut, format, out);
                if (err != 0) {
                    throw new IOException("Entwicklung nativ fehlgeschlagen (" + err + ")");
                }
                sink.write(out, n * stride);
                if (p != null && !p.step(y + n, h)) {
                    throw new IOException("abgebrochen");
                }
            }
            return;
        }

        int[] blk = m.black;
        int[][] ring = new int[3][fullW];
        int[] raw = new int[m.rawWidth];
        byte[] line = new byte[stride];
        load(src, enhanced && y0 == 0 ? 1 : y0 - 1, raw, ring[0], m, scale, blk);
        load(src, y0, raw, ring[1], m, scale, blk);
        for (int y = 0; y < h; y++) {
            int ry = y0 + y;
            int[] prev = ring[y % 3], cur = ring[(y + 1) % 3], next = ring[(y + 2) % 3];
            load(src, enhanced && ry == m.height - 1 ? ry - 1 : ry + 1, raw, next, m, scale, blk);
            int rowPhase = (ry & 1) * 2;
            int o = 0;
            if (format == 1 || format == 2) {
                line[o++] = 1;
            }
            int pr = 0, pg = 0, pb = 0;
            for (int x = 0; x < w; x++) {
                int rx = x0 + x;
                int left = rx == 0 ? 1 : rx - 1, right = rx == fullW - 1 ? rx - 1 : rx + 1;
                int c = m.cfa[rowPhase + (rx & 1)];
                int r, g, b;
                int v = cur[rx];
                if (c == 1) {
                    int hc = m.cfa[rowPhase + ((rx + 1) & 1)];
                    int hv = (cur[left] + cur[right]) >> 1;
                    int vv = (prev[rx] + next[rx]) >> 1;
                    g = v;
                    if (hc == 0) {
                        r = hv;
                        b = vv;
                    } else {
                        r = vv;
                        b = hv;
                    }
                } else {
                    g = enhanced ? AlphaCfaRows.green(cur[left], cur[right], prev[rx], next[rx]) : (cur[left] + cur[right] + prev[rx] + next[rx]) >> 2;
                    int d = (prev[left] + prev[right] + next[left] + next[right]) >> 2;
                    if (c == 0) {
                        r = v;
                        b = d;
                    } else {
                        r = d;
                        b = v;
                    }
                }
                double gain = optical == null ? 1.0 : optical.gain(rx-x0, ry-y0);
                int linearR = clamp((mat[0] * r + mat[1] * g + mat[2] * b) >> 12);
                int R = gamma[optical == null ? linearR : AlphaLensCalibration.apply(linearR, gain)];
                int linearG = clamp((mat[3] * r + mat[4] * g + mat[5] * b) >> 12);
                int G = gamma[optical == null ? linearG : AlphaLensCalibration.apply(linearG, gain)];
                int linearB = clamp((mat[6] * r + mat[7] * g + mat[8] * b) >> 12);
                int B = gamma[optical == null ? linearB : AlphaLensCalibration.apply(linearB, gain)];
                if (format == 3) {
                    line[o] = (byte) (R >> 8);
                    line[o + 1] = (byte) (G >> 8);
                    line[o + 2] = (byte) (B >> 8);
                    o += 3;
                    continue;
                }
                if (format == 2) {
                    line[o] = (byte) ((R >> 8) - (pr >> 8));
                    line[o + 1] = (byte) ((G >> 8) - (pg >> 8));
                    line[o + 2] = (byte) ((B >> 8) - (pb >> 8));
                    pr = R;
                    pg = G;
                    pb = B;
                    o += 3;
                    continue;
                }
                if (format == 1) {
                    // PNG filter Sub on bytes: each byte minus the same byte of the previous pixel
                    line[o] = (byte) ((R >> 8) - (pr >> 8));
                    line[o + 1] = (byte) ((R & 0xFF) - (pr & 0xFF));
                    line[o + 2] = (byte) ((G >> 8) - (pg >> 8));
                    line[o + 3] = (byte) ((G & 0xFF) - (pg & 0xFF));
                    line[o + 4] = (byte) ((B >> 8) - (pb >> 8));
                    line[o + 5] = (byte) ((B & 0xFF) - (pb & 0xFF));
                    pr = R;
                    pg = G;
                    pb = B;
                } else {
                    line[o] = (byte) R;
                    line[o + 1] = (byte) (R >> 8);
                    line[o + 2] = (byte) G;
                    line[o + 3] = (byte) (G >> 8);
                    line[o + 4] = (byte) B;
                    line[o + 5] = (byte) (B >> 8);
                }
                o += 6;
            }
            sink.write(line, stride);
            if (p != null && !p.step(y + 1, h)) {
                throw new IOException("abgebrochen");
            }
        }
    }

    private static void load(Rows src, int y, int[] raw, int[] out, RawFile m, int[] scale, int[] blk) throws IOException {
        y = Math.max(0, Math.min(m.height - 1, y));
        src.row(y, raw);
        int phase = (y & 1) * 2;
        for (int x = 0; x < m.width; x++) {
            int c = m.cfa[phase + (x & 1)];
            int v = raw[x] - blk[phase + (x & 1)];
            if (v < 0) {
                v = 0;
            }
            long s = ((long) v * scale[c]) >> 12;
            out[x] = s > 65535 ? 65535 : (int) s;
        }
    }

    private static int clamp(int v) {
        return v < 0 ? 0 : v > 65535 ? 65535 : v;
    }

    private static int[] srgbLut() {
        int[] lut = new int[65536];
        for (int i = 0; i < lut.length; i++) {
            double x = i / 65535.0;
            double y = x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055;
            lut[i] = (int) Math.round(Math.max(0, Math.min(1, y)) * 65535);
        }
        return lut;
    }

    /** sRGB from white balanced camera RGB: inverse of (XYZ→camera × sRGB→XYZ), rows normalised */
    static float[] rgbFromCam(int[] xyzToCam) {
        double[][] xyzRgb = {
            {0.412453, 0.357580, 0.180423},
            {0.212671, 0.715160, 0.072169},
            {0.019334, 0.119193, 0.950227}};
        double[][] camRgb = new double[3][3];
        for (int i = 0; i < 3; i++) {
            double sum = 0;
            for (int j = 0; j < 3; j++) {
                double s = 0;
                for (int k = 0; k < 3; k++) {
                    s += xyzToCam[i * 3 + k] / 10000.0 * xyzRgb[k][j];
                }
                camRgb[i][j] = s;
                sum += s;
            }
            for (int j = 0; j < 3; j++) {
                camRgb[i][j] /= sum;
            }
        }
        double[][] inv = invert(camRgb);
        float[] out = new float[9];
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                out[i * 3 + j] = (float) inv[i][j];
            }
        }
        return out;
    }

    private static double[][] invert(double[][] a) {
        double det = a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
                - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
                + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]);
        double[][] r = new double[3][3];
        r[0][0] = (a[1][1] * a[2][2] - a[1][2] * a[2][1]) / det;
        r[0][1] = (a[0][2] * a[2][1] - a[0][1] * a[2][2]) / det;
        r[0][2] = (a[0][1] * a[1][2] - a[0][2] * a[1][1]) / det;
        r[1][0] = (a[1][2] * a[2][0] - a[1][0] * a[2][2]) / det;
        r[1][1] = (a[0][0] * a[2][2] - a[0][2] * a[2][0]) / det;
        r[1][2] = (a[0][2] * a[1][0] - a[0][0] * a[1][2]) / det;
        r[2][0] = (a[1][0] * a[2][1] - a[1][1] * a[2][0]) / det;
        r[2][1] = (a[0][1] * a[2][0] - a[0][0] * a[2][1]) / det;
        r[2][2] = (a[0][0] * a[1][1] - a[0][1] * a[1][0]) / det;
        return r;
    }

    // ---- TIFF 16 bit ----

    public static void writeTiff(File out, Rows src, TiffOut.Lens lens, String software, Progress p) throws IOException {
        writeTiff(out, src, lens, software, p, false, null);
    }

    public static void writeEnhancedTiff(File out, Rows src, TiffOut.Lens lens, String software, Progress p) throws IOException {
        writeTiff(out, src, lens, software, p, true, null);
    }

    public static void writeFilteredTiff(File out, Rows src, TiffOut.Lens lens, String software, Progress p, AlphaRgbRows.Strength strength) throws IOException {
        if (strength == null) throw new IllegalArgumentException("strength");
        writeTiff(out, src, lens, software, p, true, strength);
    }

    private static void writeTiff(File out, Rows src, TiffOut.Lens lens, String software, Progress p, boolean enhanced, AlphaRgbRows.Strength strength) throws IOException {
        if (enhanced) src = AlphaSensorCalibration.optional(src);
        RawFile m = src.meta();
        final int w = m.cropW, h = m.cropH;
        AlphaLensCalibration optical = enhanced ? AlphaLensCalibration.optional(m) : null;
        TiffOut.Dir root = new TiffOut.Dir();
        root.longs(0x00fe, 0);
        root.longs(0x0100, w);
        root.longs(0x0101, h);
        root.shorts(0x0102, 16, 16, 16);
        root.shorts(0x0103, 1);
        root.shorts(0x0106, 2);
        root.shorts(0x0115, 3);
        root.longs(0x0116, h);
        root.longs(0x0117, (long) w * h * 6);
        root.shorts(0x011c, 1);
        root.rationals(0x011a, false, 300, 1);
        root.rationals(0x011b, false, 300, 1);
        root.shorts(0x0128, 2);
        TiffOut.Dir exif = TiffOut.metadata(m, root, lens, software);
        // JPEG/compressed-data tags of the ARW do not belong into a TIFF
        exif.remove(0x9101).remove(0x9102).remove(0xa002).remove(0xa003);
        byte[] head = TiffOut.layout(root, 0x0111);
        final OutputStream o = open(out);
        boolean ok = false;
        try {
            o.write(head);
            ByteSink output = new ByteSink() {
                @Override
                public void write(byte[] b, int len) throws IOException {
                    o.write(b, 0, len);
                }
            };
            AlphaRgbRows filter = strength == null ? null : new AlphaRgbRows(w, h, strength, output, optical == null ? 0 : optical.corner, AlphaLensCalibration.apertureOrUnknown(m), AlphaLensCalibration.isoOrUnknown(m), optical == null ? 0 : optical.psf);
            ByteSink target = filter == null ? output : filter;
            AlphaGeometryRows geometry = optical != null && (optical.distortion != 0 || optical.red != 0 || optical.blue != 0) ? new AlphaGeometryRows(w,h,optical.distortion,optical.red,optical.blue,target) : null;
            develop(src, 0, geometry == null ? target : geometry, p, enhanced, optical);
            if (geometry != null) geometry.finish();
            if (filter != null) filter.finish();
            o.close();
            ok = true;
        } finally {
            try { o.close(); } finally {
            if (!ok) {
                //noinspection ResultOfMethodCallIgnored
                out.delete();
            }
            }
        }
    }

    // ---- PNG 16 bit ----

    public static void writePng(File out, Rows src, TiffOut.Lens lens, String software, Progress p) throws IOException {
        writePng(out, src, 16, lens, software, p);
    }

    /** bits 16 or 8 per channel */
    public static void writePng(File out, Rows src, final int bits, TiffOut.Lens lens, String software, Progress p) throws IOException {
        RawFile m = src.meta();
        final int w = m.cropW, h = m.cropH;
        final OutputStream o = open(out);
        boolean ok = false;
        final Deflater def = new Deflater(1);
        // Photo data after the Sub filter barely repeats: Huffman only is as small and faster
        def.setStrategy(Deflater.HUFFMAN_ONLY);
        try {
            o.write(new byte[]{(byte) 0x89, 'P', 'N', 'G', '\r', '\n', 0x1A, '\n'});
            byte[] ihdr = new byte[13];
            be32(ihdr, 0, w);
            be32(ihdr, 4, h);
            ihdr[8] = (byte) (bits == 8 ? 8 : 16);
            ihdr[9] = 2;
            chunk(o, "IHDR", ihdr, 0, 13);
            chunk(o, "sRGB", new byte[]{0}, 0, 1);
            byte[] exif = TiffOut.exifBlock(m, lens, software);
            chunk(o, "eXIf", exif, 0, exif.length);
            if (nativeOn()) {
                // Parallel deflate on all cores: zlib header, raw deflate parts, Adler-32
                final int CH = 2 * 1024 * 1024;
                final byte[] in = new byte[CH];
                final byte[] zout = new byte[CH + CH / 8 + 8192];
                final long[] adler = {1};
                final int[] fill = {0};
                chunk(o, "IDAT", new byte[]{0x78, 0x01}, 0, 2);
                develop(src, bits == 8 ? 2 : 1, new ByteSink() {
                    @Override
                    public void write(byte[] b, int len) throws IOException {
                        int off = 0;
                        while (off < len) {
                            int n = Math.min(len - off, CH - fill[0]);
                            System.arraycopy(b, off, in, fill[0], n);
                            fill[0] += n;
                            off += n;
                            if (fill[0] == CH) {
                                int z = RawCore.deflate(in, CH, 1, false, zout, adler);
                                if (z < 0) {
                                    throw new IOException("Kompression fehlgeschlagen (" + z + ")");
                                }
                                chunk(o, "IDAT", zout, 0, z);
                                fill[0] = 0;
                            }
                        }
                    }
                }, p);
                int z = RawCore.deflate(in, fill[0], 1, true, zout, adler);
                if (z < 0) {
                    throw new IOException("Kompression fehlgeschlagen (" + z + ")");
                }
                byte[] tail = new byte[4];
                be32(tail, 0, adler[0]);
                byte[] last = new byte[z + 4];
                System.arraycopy(zout, 0, last, 0, z);
                System.arraycopy(tail, 0, last, z, 4);
                chunk(o, "IDAT", last, 0, last.length);
            } else {
                final byte[] buf = new byte[128 * 1024];
                develop(src, bits == 8 ? 2 : 1, new ByteSink() {
                    @Override
                    public void write(byte[] b, int len) throws IOException {
                        def.setInput(b, 0, len);
                        while (!def.needsInput()) {
                            int n = def.deflate(buf);
                            if (n > 0) {
                                chunk(o, "IDAT", buf, 0, n);
                            }
                        }
                    }
                }, p);
                def.finish();
                while (!def.finished()) {
                    int n = def.deflate(buf);
                    if (n > 0) {
                        chunk(o, "IDAT", buf, 0, n);
                    }
                }
            }
            chunk(o, "IEND", new byte[0], 0, 0);
            o.close();
            ok = true;
        } finally {
            try { def.end(); } finally {
                try { o.close(); } finally { if (!ok) out.delete(); }
            }
        }
    }

    private static void chunk(OutputStream o, String type, byte[] d, int off, int len) throws IOException {
        byte[] head = new byte[8];
        be32(head, 0, len);
        byte[] t = type.getBytes("ISO-8859-1");
        System.arraycopy(t, 0, head, 4, 4);
        o.write(head);
        o.write(d, off, len);
        CRC32 crc = new CRC32();
        crc.update(t);
        crc.update(d, off, len);
        byte[] c = new byte[4];
        be32(c, 0, crc.getValue());
        o.write(c);
    }

    private static void be32(byte[] b, int p, long v) {
        b[p] = (byte) (v >> 24);
        b[p + 1] = (byte) (v >> 16);
        b[p + 2] = (byte) (v >> 8);
        b[p + 3] = (byte) v;
    }

    // ---- combining several files ----

    public enum Mode {
        MEAN, SUM, MAX, FOCUS
    }

    /** Opens the files and checks that they fit together (same camera, same size) */
    public static Rows combine(List<File> files, Mode mode) throws IOException {
        return combine(files, mode, null);
    }

    public static Rows combine(List<File> files, Mode mode, Progress screening) throws IOException {
        // Bound signed 32-bit accumulators even for full 16-bit source values.
        if (files==null || mode==null || files.size()<2 || files.size()>4096)
            throw new IOException("RAW stack requires 2–4096 frames");
        java.util.HashSet<File> seen=new java.util.HashSet<File>();
        for (File file:files)
            if (file==null || !seen.add(file.getCanonicalFile()))
                throw new IOException("Duplicate or missing RAW source");
        if (mode == Mode.FOCUS && files.size() > FOCUS_MAX) {
            // Focus stacking keeps a row cache per file; more would not fit into the 24 MB heap
            throw new IOException("Fokus-Stacking höchstens " + FOCUS_MAX + " Bilder");
        }
        final RawFile[] f = new RawFile[files.size()];
        try {
            for (int i = 0; i < f.length; i++) {
                if (Thread.currentThread().isInterrupted())
                    throw new IOException("RAW opening interrupted");
                f[i] = new RawFile(files.get(i));
                // The card allows only a few open files: each file is closed after every block
                f[i].transientIo = true;
                if (i > 0) {
                    if (!stackCompatible(f[0],f[i])) throw new IOException("RAW sensor layout or calibration mismatch: "+files.get(i).getName());
                    f[i].dropMeta();
                }
            }
            if (mode == Mode.MEAN) return guardedMean(f, screening);
        } catch (IOException | RuntimeException | Error e) {
            for (RawFile r : f) {
                if (r != null) {
                    r.close();
                }
            }
            throw e;
        }
        if (mode == Mode.FOCUS) {
            return new FocusStack(f);
        }
        return new Simple(f, mode);
    }

    static final int MAX_GUARDED_FRAMES = 24;

    private static Rows guardedMean(RawFile[] files, Progress progress) throws IOException {
        long[] scores = new long[files.length];
        int[][] cached = files.length <= MAX_GUARDED_FRAMES ? new int[files.length][] : null;
        int[][] phases = cached == null ? null : new int[files.length][4 * AlphaRawStackQuality.MAX_SAMPLES];
        int[] reference = null;
        int best = 0;
        int total = 2 * files.length;
        for (int i = 0; i < files.length; i++) {
            checkScreening(progress, i, total);
            int[] samples = AlphaRawStackQuality.sample(files[i], phases == null ? null : phases[i]);
            scores[i] = AlphaRawStackQuality.detail(samples);
            if (cached != null) cached[i] = samples;
            if (i == 0 || scores[i] > scores[best]) {
                best = i;
                reference = samples;
            }
        }
        if (cached != null) {
            best = AlphaExposureMatch.reference(cached, phases, scores, files[0]);
            reference = cached[best];
        }
        java.util.ArrayList<RawFile> kept = new java.util.ArrayList<RawFile>();
        // Preserve the selected reference's original metadata even when it was opened as a secondary frame.
        RawFile selected = files[best];
        if (best != 0) {
            RawFile restored = new RawFile(selected.file);
            selected.close();
            files[best] = restored;
            restored.transientIo = true;
            selected = restored;
        }
        kept.add(selected);
        java.util.ArrayList<int[]> shifts = new java.util.ArrayList<int[]>();
        shifts.add(null);
        int[] gains = cached == null ? null : new int[files.length];
        if (gains != null) gains[0] = AlphaExposureMatch.ONE;
        byte[] preview = new byte[AlphaRawStackQuality.GRID * AlphaRawStackQuality.GRID];
        for (int i = 0; i < files.length; i++) {
            checkScreening(progress, files.length + i, total);
            if (i == best) continue;
            int[] samples = cached == null ? AlphaRawStackQuality.sample(files[i]) : cached[i];
            int gain = AlphaExposureMatch.ONE;
            long candidateDetail = scores[i];
            if (phases != null && samples != null && scores[best] > 0) {
                gain = AlphaExposureMatch.estimate(phases[best], phases[i], samples.length, selected.black, selected.white);
                if (gain != AlphaExposureMatch.ONE) {
                    samples = AlphaExposureMatch.normalized(phases[i], samples.length, selected, gain);
                    candidateDetail = AlphaRawStackQuality.detail(samples);
                }
            }
            String reason = AlphaRawStackQuality.rejection(reference, samples, scores[best], candidateDetail);
            AlphaRawStackQuality.Alignment alignment = cached != null
                    && "sampled region disagreement".equals(reason)
                    ? AlphaRawStackQuality.alignment(files[i], reference, scores[best], cached[i]) : null;
            int[] shift = alignment == null ? null : alignment.shift;
            // Search windows are unscaled. Only a shift that passed the original
            // photometric checks can supersede an unregistered exposure estimate.
            if (shift != null) gain = AlphaExposureMatch.ONE;
            if (alignment != null && alignment.geometry != null) reason = alignment.geometry;
            boolean local = cached != null && "sampled region disagreement".equals(reason)
                    && AlphaRawStackQuality.localDisagreement(reference, samples);
            if (reason == null || shift != null || local) {
                if (gains != null) gains[kept.size()] = gain;
                kept.add(files[i]);
                shifts.add(shift);
                AlphaRawStackQuality.markPreview(preview, reference,
                        shift == null ? samples : alignment.samples);
                if (local && shift == null) Log.info("RAW mean local screening " + files[i].file.getName());
                if (shift != null) {
                    Log.info("RAW mean aligned " + files[i].file.getName() + " by " + shift[0] + "," + shift[1]);
                }
            } else {
                Log.info("RAW mean rejected " + files[i].file.getName() + ": " + reason);
                if (progress != null) progress.rejected(files[i].file, reason);
                files[i].close();
            }
        }
        checkScreening(progress, total, total);
        Log.info("RAW mean retained " + kept.size() + "/" + files.length
                + ", reference " + selected.file.getName());
        if (kept.size() == 1) return single(selected);
        Simple result = new Simple(kept.toArray(new RawFile[0]), Mode.MEAN,
                cached != null ? shifts.toArray(new int[0][]) : null, gains);
        result.preview = preview;
        return result;
    }

    private static void checkScreening(Progress progress, int done, int total) throws IOException {
        if (Thread.currentThread().isInterrupted())
            throw new IOException("RAW processing interrupted");
        if (progress != null && !progress.step(done, total))
            throw new IOException("abgebrochen");
    }

    /** Reject mismatched mosaics, camera identities, and incompatible sample calibration. */
    static boolean stackCompatible(RawFile a,RawFile b) {
        return a!=null && b!=null && !a.model.isEmpty() && !a.make.isEmpty()
            && a.make.equals(b.make) && a.model.equals(b.model)
            && a.rawWidth==b.rawWidth && a.rawHeight==b.rawHeight
            && a.width==b.width && a.height==b.height
            && a.cropX==b.cropX && a.cropY==b.cropY && a.cropW==b.cropW && a.cropH==b.cropH
            && a.compression==b.compression && a.bitsPerSample==b.bitsPerSample
            && a.white==b.white && java.util.Arrays.equals(a.black,b.black)
            && java.util.Arrays.equals(a.cfa,b.cfa);
    }

    /** Sum in sensor space: retain each of the four distinct CFA black levels once. */
    static int sumSample(int accumulated,int count,int black,int white) {
        long v=(long)accumulated-(long)black*(count-1);
        return (int)Math.max(0,Math.min((long)white,v));
    }

    /** Focus stacking keeps a cache of rows per file (about 0.8 MB each) */
    public static final int FOCUS_MAX = 10;

    /**
     * Mean, sum and maximum in bands of 32 rows: the band is read from one file after the other
     * into a shared buffer, so memory and open files stay the same for any number of pictures
     * (star trails with hundreds of frames).
     */
    private static final class Simple implements Rows {
        /** Rows per band: each band opens every file once, so larger bands mean fewer opens */
        private final int band;
        private final RawFile[] f;
        private final Mode mode;
        private final int w;
        private final int[] acc;
        /** Only for the Java decoder; natively the decoder combines straight into acc */
        private int[] tmp;
        private int bandY = -1, bandN;

        private byte[] preview;
        private AlphaMergeReport report;

        @Override
        public void trackMerge() {
            if (shifts != null) {
                report = new AlphaMergeReport(w, f[0].height);
                for (int i = 1; i < f.length; i++) {
                    if (gains[i] != AlphaExposureMatch.ONE) report.exposure(f[i].file.getName(), gains[i]);
                }
                bandY = -1; // A band read before tracking lacks its squared weights.
            }
        }

        @Override
        public AlphaMergeReport.Result mergeResult() {
            return shifts == null ? Rows.super.mergeResult() : report == null ? null : report.complete();
        }

        @Override
        public byte[] mergePreview() {
            return preview == null ? null : preview.clone();
        }

        private final int[][] shifts;
        private final int[] gains;
        private AlphaImpulseGuard impulses;
        private int[] isolated;
        private int left, right, top, bottom;
        private int[] reference;
        private byte[] counts;
        private byte[] weights;
        private int[] guardReference;
        private boolean[] rejected;
        private int guardTop, guardBottom;
        private int motionThreshold;
        private long excluded;

        Simple(RawFile[] f, Mode mode) {
            this(f, mode, null, null);
        }

        Simple(RawFile[] f, Mode mode, int[][] shifts, int[] gains) {
            this.gains = gains;
            this.f = f;
            this.shifts = shifts;
            this.mode = mode;
            w = f[0].width;
            right = w;
            bottom = f[0].height;
            if (shifts != null) {
                for (int[] shift : shifts) {
                    if (shift == null) continue;
                    left = Math.max(left, -shift[0]);
                    right = Math.min(right, w - shift[0]);
                    top = Math.max(top, -shift[1]);
                    bottom = Math.min(bottom, f[0].height - shift[1]);
                }
            }
            int b = shifts == null ? 128 : 32;
            if (shifts != null) {
                motionThreshold = Math.max(32, (f[0].white - f[0].black[0]) / 32);
            }
            int[] a = null;
            // 128 rows of a 24 MP file: 3 MB; fall back to smaller bands if the heap is short
            while (a == null) {
                try {
                    a = new int[b * w];
                } catch (OutOfMemoryError e) {
                    if (b <= 16) {
                        throw e;
                    }
                    b /= 2;
                }
            }
            band = b;
            acc = a;
            Log.info("combine " + mode + " " + f.length + " files, band " + band + " rows");
        }

        @Override
        public RawFile meta() {
            return f[0];
        }

        @Override
        public int frameCount() { return f.length; }

        private long readMs, mixMs;

        private void loadBand(int y0) throws IOException {
            checkFusionCancellation();
            int n = Math.min(band, f[0].height - y0);
            int len = n * w;
            long t0 = System.currentTimeMillis();
            if (shifts == null) {
                f[0].readBand(y0, n, acc);
            } else {
                prepareGuardBand(y0, n);
            }
            readMs += System.currentTimeMillis() - t0;
            for (int i = 1; i < f.length; i++) {
                t0 = System.currentTimeMillis();
                if (shifts != null) {
                    addAlignedBand(i, y0, n);
                    continue;
                }
                // Native: decode and combine in one pass, row by row in the decoder threads
                if (f[i].combineBand(y0, n, acc, mode == Mode.MAX ? 1 : 0)) {
                    readMs += System.currentTimeMillis() - t0;
                    continue;
                }
                if (tmp == null) {
                    tmp = new int[band * w];
                }
                f[i].readBand(y0, n, tmp);
                long t1 = System.currentTimeMillis();
                readMs += t1 - t0;
                if (nativeOn()) {
                    RawCore.combine(mode == Mode.MAX ? 1 : 0, acc, tmp, len);
                    mixMs += System.currentTimeMillis() - t1;
                    continue;
                }
                if (mode == Mode.MAX) {
                    for (int x = 0; x < len; x++) {
                        if (tmp[x] > acc[x]) {
                            acc[x] = tmp[x];
                        }
                    }
                } else {
                    for (int x = 0; x < len; x++) {
                        acc[x] += tmp[x];
                    }
                }
            }
            if (shifts != null) impulses.finish(f.length - 1, acc, counts, weights);
            bandY = y0;
            bandN = n;
        }

        private void prepareGuardBand(int y0, int n) throws IOException {
            if (reference == null) {
                reference = new int[band * w];
                counts = new byte[band * w];
                weights = new byte[band * w];
                guardReference = new int[(band + 2 * AlphaMergeWeights.HALO_ROWS) * w];
                tmp = new int[(band + 2 * AlphaMergeWeights.HALO_ROWS) * w];
                int columns = (right - left + 15) / 16;
                rejected = new boolean[((band + 2 * AlphaMergeWeights.HALO_ROWS) / 2) * columns];
                isolated = new int[rejected.length];
                impulses = new AlphaImpulseGuard(w, columns, band, motionThreshold);
            }
            int first = Math.max(0, y0 - AlphaMergeWeights.HALO_ROWS);
            int last = Math.min(y0 + n + AlphaMergeWeights.HALO_ROWS, f[0].height);
            f[0].readBand(first, last - first, guardReference);
            System.arraycopy(guardReference, (y0 - first) * w, reference, 0, n * w);
            for (int i = 0; i < n * w; i++) acc[i] = AlphaMergeWeights.FULL * reference[i];
            java.util.Arrays.fill(counts, 0, n * w, (byte) 1);
            java.util.Arrays.fill(weights, 0, n * w, (byte) AlphaMergeWeights.FULL);
            impulses.reset();
            if (report != null) report.beginBand(n * w);
            guardTop = Math.max(first, top);
            guardBottom = Math.min(last, bottom);
            // Move the reference overlap to the start of the halo buffer for direct comparison.
            if (guardBottom > guardTop) {
                System.arraycopy(guardReference, (guardTop - first) * w,
                        guardReference, 0, (guardBottom - guardTop) * w);
            }
        }

        private static void checkFusionCancellation() throws IOException {
            if (Thread.currentThread().isInterrupted()) {
                throw new IOException("RAW fusion interrupted");
            }
        }

        private void addAlignedBand(int frame, int y0, int n) throws IOException {
            checkFusionCancellation();
            int rows = guardBottom - guardTop;
            int start = Math.max(y0, top);
            int end = Math.min(y0 + n, bottom);
            if (start >= end) return;
            int[] shift = shifts[frame];
            int dx = shift == null ? 0 : shift[0];
            int dy = shift == null ? 0 : shift[1];
            f[frame].readBand(guardTop + dy, rows, tmp);
            if (gains[frame] != AlphaExposureMatch.ONE) {
                // Never infer a matched highlight from saturated data. A negative
                // sentinel excludes that region from both merging and defect voting.
                int white = f[0].white;
                for (int row = 0; row < rows; row++) {
                    int phase = ((guardTop + row) & 1) * 2;
                    for (int x = left; x < right; x++) {
                        int pos = row * w + x;
                        int v = tmp[pos + dx];
                        int scaled = AlphaExposureMatch.apply(v, f[0].black[phase + (x & 1)], gains[frame]);
                        tmp[pos + dx] = v >= white || scaled >= white || guardReference[pos] >= white ? -1 : scaled;
                    }
                }
            }
            int columns = (right - left + 15) / 16;
            int groups = (rows + 1) / 2;
            for (int group = 0; group < groups; group++) {
                checkFusionCancellation();
                for (int tile = 0; tile < columns; tile++) {
                    int x = left + tile * 16, stop = Math.min(right, x + 16);
                    int suspect = -1;
                    boolean differs = false;
                    for (int row = 2 * group; row < Math.min(rows, 2 * group + 2) && !differs; row++) {
                        int offset = row * w;
                        for (int col = x; col < stop; col++) {
                            int sample = tmp[offset + dx + col];
                            int difference = Math.abs(guardReference[offset + col] - sample);
                            if (sample < 0) {
                                differs = true;
                                break;
                            }
                            if (difference > motionThreshold) {
                                if (suspect < 0 && impulses.isolated(guardReference, tmp, dx, col, row, left, right, rows)) {
                                    suspect = offset + col;
                                } else {
                                    differs = true;
                                    break;
                                }
                            }
                        }
                    }
                    rejected[group * columns + tile] = differs;
                    isolated[group * columns + tile] = suspect;
                }
            }
            for (int y = start; y < end; y++) {
                int src = (y - guardTop) * w + dx;
                int dst = (y - y0) * w;
                int group = (y - guardTop) / 2;
                for (int tile = 0; tile < columns; tile++) {
                    int cell = group * columns + tile;
                    int x = left + tile * 16, stop = Math.min(right, x + 16);
                    if (rejected[cell]) {
                        excluded += stop - x;
                        continue;
                    }
                    int vertical = AlphaMergeWeights.vertical(rejected, cell, columns, group, groups);
                    boolean west = tile > 0 && rejected[cell - 1];
                    boolean east = tile + 1 < columns && rejected[cell + 1];
                    for (int col = x; col < stop; col++) {
                        if (isolated[cell] == src + col - dx) {
                            impulses.exclude(y - y0, col, ((y - y0) / 2) * columns + tile,
                                    guardReference, isolated[cell], tmp[src + col]);
                            continue;
                        }
                        // Use the same weight for both samples in a Bayer pair.
                        int weight = AlphaMergeWeights.pair(vertical, west, east, col, x, stop);
                        acc[dst + col] += weight * tmp[src + col];
                        weights[dst + col] += weight;
                        counts[dst + col]++;
                        if (report != null && weight < AlphaMergeWeights.FULL) report.recordWeight(dst + col, weight);
                    }
                }
            }
        }

        @Override
        public void row(int y, int[] out) throws IOException {
            if (bandY < 0 || y < bandY || y >= bandY + bandN) {
                loadBand(y - y % band);
            }
            System.arraycopy(acc, (y - bandY) * w, out, 0, w);
            if (mode == Mode.MAX) {
                return;
            }
            if (shifts != null) {
                int start = (y - bandY) * w;
                boolean inside = y >= top && y < bottom;
                if (inside) {
                    for (int x = left; x < right; x++) {
                        int weight = weights[start + x];
                        out[x] = (out[x] + weight / 2) / weight;
                    }
                }
                // Outside the common overlap every pixel is supplied by the reference.
                if (inside) {
                    System.arraycopy(reference, start, out, 0, left);
                    System.arraycopy(reference, start + right, out, right, w - right);
                } else {
                    System.arraycopy(reference, start, out, 0, w);
                }
                if (report != null) {
                    report.impulses(y, impulses.repairs(y - bandY), impulses.exclusions(y - bandY, f.length - 1));
                    report.row(y, out, reference, counts, weights, start, inside ? left : 0, inside ? right : 0);
                }
                return;
            }
            if (mode == Mode.MEAN) {
                if (nativeOn()) {
                    RawCore.finish(0, out, w, f.length, 0, f[0].white);
                    return;
                }
                int n = f.length, half = n / 2;
                for (int x = 0; x < w; x++) out[x] = (out[x] + half) / n;
            } else {
                // The old native finish and Java path used only the left pixel's black.
                // Keep native accumulation, but finish SUM with the actual CFA phase.
                int phase=(y&1)*2;
                for(int x=0;x<w;x++) out[x]=sumSample(out[x],f.length,f[0].black[phase+(x&1)],f[0].white);
            }
        }

        @Override
        public void close() {
            Log.info("combine " + mode + " " + f.length + " files: lesen+entpacken " + readMs + " ms, verrechnen " + mixMs + " ms, local exclusions " + excluded);
            for (RawFile r : f) {
                r.close();
            }
        }
    }

    /**
     * Focus stacking on the sensor data: per 2x2 block the file with the most local contrast
     * (Laplacian of the block brightness, smoothed over 7x3 blocks). Assumes a tripod: the
     * files are not aligned.
     */
    private static final class FocusStack implements Rows {
        private static final int R = 3;
        private final RawFile[] f;
        private final int n, w, qw, qh;
        /** Per file: CFA rows ring (6), block brightness ring (5), smoothed sharpness ring (3) */
        private final int[][][] cfa, lum, sharp;
        private final int[] tmpL;
        private int nextQ;
        private final int[] odd;
        private int oddFor = -1;
        public int[] picks;

        FocusStack(RawFile[] f) {
            this.f = f;
            n = f.length;
            w = f[0].width;
            qw = w / 2;
            qh = f[0].height / 2;
            cfa = new int[n][6][f[0].rawWidth];
            lum = new int[n][5][qw];
            sharp = new int[n][3][qw];
            tmpL = new int[qw + 1];
            odd = new int[f[0].rawWidth];
            picks = new int[n];
        }

        @Override
        public RawFile meta() {
            return f[0];
        }

        private void readQuad(int s, int q) throws IOException {
            int qc = Math.max(0, Math.min(qh - 1, q));
            // Two CFA rows per block row, stored at slots (q mod 3)*2 and +1
            int slot = ((q % 3) + 3) % 3 * 2;
            int[] a = cfa[s][slot];
            int[] b = cfa[s][slot + 1];
            f[s].readRow(qc * 2, a);
            f[s].readRow(qc * 2 + 1, b);
            int[] l = lum[s][((q % 5) + 5) % 5];
            for (int j = 0; j < qw; j++) {
                l[j] = a[2 * j] + a[2 * j + 1] + b[2 * j] + b[2 * j + 1];
            }
        }

        /** Smoothed sharpness of block row k (needs brightness rows k-1..k+1) */
        private void sharpRow(int s, int k) {
            int[] lm = lum[s][((k - 1) % 5 + 5) % 5], l0 = lum[s][(k % 5 + 5) % 5], lp = lum[s][((k + 1) % 5 + 5) % 5];
            if (k - 1 < 0) {
                lm = l0;
            }
            if (k + 1 >= qh) {
                lp = l0;
            }
            tmpL[0] = 0;
            for (int j = 0; j < qw; j++) {
                int left = l0[j > 0 ? j - 1 : j], right = l0[j < qw - 1 ? j + 1 : j];
                int v = 4 * l0[j] - left - right - lm[j] - lp[j];
                tmpL[j + 1] = tmpL[j] + (v < 0 ? -v : v);
            }
            int[] out = sharp[s][(k % 3 + 3) % 3];
            for (int j = 0; j < qw; j++) {
                int lo = Math.max(0, j - R), hi = Math.min(qw, j + R + 1);
                out[j] = tmpL[hi] - tmpL[lo];
            }
        }

        @Override
        public void row(int y, int[] out) throws IOException {
            int q = y / 2;
            if ((y & 1) == 1 && oddFor == q) {
                System.arraycopy(odd, 0, out, 0, w);
                return;
            }
            // Advance the pipeline until block row q can be decided
            while (nextQ <= q + 2) {
                for (int s = 0; s < n; s++) {
                    readQuad(s, nextQ);
                    if (nextQ - 1 >= 0) {
                        sharpRow(s, nextQ - 1);
                    }
                }
                nextQ++;
            }
            int even = ((q % 3) + 3) % 3 * 2;
            for (int j = 0; j < qw; j++) {
                int best = 0;
                long bestV = -1;
                for (int s = 0; s < n; s++) {
                    long v = (long) sharp[s][((q - 1) % 3 + 3) % 3][j] * (q > 0 ? 1 : 0)
                            + sharp[s][(q % 3 + 3) % 3][j]
                            + (q + 1 < qh ? sharp[s][((q + 1) % 3 + 3) % 3][j] : 0);
                    if (v > bestV) {
                        bestV = v;
                        best = s;
                    }
                }
                picks[best]++;
                int[] a = cfa[best][even], b = cfa[best][even + 1];
                out[2 * j] = a[2 * j];
                out[2 * j + 1] = a[2 * j + 1];
                odd[2 * j] = b[2 * j];
                odd[2 * j + 1] = b[2 * j + 1];
            }
            for (int x = qw * 2; x < w; x++) {
                out[x] = cfa[0][even][x];
                odd[x] = cfa[0][even + 1][x];
            }
            oddFor = q;
            if ((y & 1) == 1) {
                System.arraycopy(odd, 0, out, 0, w);
            }
        }

        @Override
        public void close() {
            for (RawFile r : f) {
                r.close();
            }
        }
    }

    /** Batch 1: Production RAW adaptive fusion via AlphaRcComputationalModes. */
    public static int[] combineAdaptiveRc(
            int[][] frames, int width, int height, int blackLevel, int whiteLevel,
            double motionSigma, AlphaRcSessionManager session) {
        if (frames == null || frames.length < 2) {
            throw new IllegalArgumentException("Need >= 2 frames");
        }
        long tileBytes = (long) width * (long) height * 4L;
        if (session != null && !session.tryAllocateWorkspace(tileBytes)) {
            throw new IllegalStateException("Insufficient workspace budget");
        }
        try {
            int[] out = new int[width * height];
            AlphaRcComputationalModes.fuseAdaptiveTile(frames, width, height, blackLevel, whiteLevel, motionSigma, out);
            return out;
        } finally {
            if (session != null) {
                session.releaseWorkspace(tileBytes);
            }
        }
    }

    /** Batch 2: Handheld CFA-safe affine resampling + optional deblurring. */
    public static int sampleCfaSafe(int[] src, int width, int height, int dstY, int dstX, double[] affine2x3) {
        return AlphaRcComputationalModes.sampleCfaAffineSamePhase(src, width, height, dstY, dstX, affine2x3);
    }

    /** End-to-end production adapter: combineAdaptiveRc -> RawTools.Rows -> writeTiff. */
    public static void writeAdaptiveRcTiff(
            File outTiff,
            final RawFile meta,
            final int[][] frames,
            int blackLevel,
            int whiteLevel,
            double motionSigma,
            AlphaRcSessionManager session) throws IOException {
        final int width = meta.width;
        final int height = meta.height;
        final int[] fused = combineAdaptiveRc(frames, width, height, blackLevel, whiteLevel, motionSigma, session);
        Rows rows = new Rows() {
            @Override public RawFile meta() { return meta; }
            @Override public void row(int y, int[] out) {
                System.arraycopy(fused, y * width, out, 0, width);
            }
            @Override public void close() {}
        };
        writeTiff(outTiff, rows, null, "OM-Kamera RC1", null);
    }
}
