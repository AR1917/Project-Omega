package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Read-only, preview-first DCIM media indexer and canonical path guard for selective
 * Wi-Fi transfer of ARW burst frames. Never modifies or deletes files on the card.
 */
public final class AlphaMediaIndex {
    public static final int DEFAULT_LIMIT = 200;
    public static final int MAX_LIMIT = 1000;

    public static final class MediaPair {
        public final String baseKey;
        public final String rawPath;
        public final long rawBytes;
        public final String previewPath;
        public final long previewBytes;
        public final long modifiedMs;

        MediaPair(String baseKey, String rawPath, long rawBytes,
                  String previewPath, long previewBytes, long modifiedMs) {
            this.baseKey = baseKey;
            this.rawPath = rawPath;
            this.rawBytes = rawBytes;
            this.previewPath = previewPath;
            this.previewBytes = previewBytes;
            this.modifiedMs = modifiedMs;
        }
    }

    private AlphaMediaIndex() {
    }

    /**
     * Resolve a relative path strictly inside {@code root}, rejecting traversal attempts
     * (including symlinks or encoded ".." segments). Returns null if outside root or invalid.
     */
    public static File resolveWithinRoot(File root, String relativePath) {
        if (root == null || relativePath == null || relativePath.length() == 0) {
            return null;
        }
        if (relativePath.indexOf('\0') >= 0) {
            return null;
        }
        try {
            File canonicalRoot = root.getCanonicalFile();
            String rootPath = canonicalRoot.getPath();
            String prefix = rootPath.endsWith(File.separator) ? rootPath : rootPath + File.separator;
            File candidate = new File(canonicalRoot, relativePath).getCanonicalFile();
            String candidatePath = candidate.getPath();
            if (!candidatePath.startsWith(prefix)) {
                return null;
            }
            return candidate;
        } catch (IOException e) {
            return null;
        }
    }

    /**
     * Scan {@code root/DCIM} for ARW and JPEG files, pairing matching stems so desktop
     * clients can fetch lightweight previews before downloading full 24 MP ARW files.
     */
    public static List<MediaPair> listPairs(File root, int limit) {
        if (root == null || limit <= 0) {
            return Collections.emptyList();
        }
        int capped = Math.min(limit, MAX_LIMIT);
        File dcim = new File(root, "DCIM");
        if (!dcim.isDirectory()) {
            return Collections.emptyList();
        }
        File[] folders = dcim.listFiles();
        if (folders == null) {
            return Collections.emptyList();
        }
        Arrays.sort(folders);
        Map<String, String[]> byStem = new LinkedHashMap<String, String[]>();
        Map<String, long[]> stats = new LinkedHashMap<String, long[]>();
        String rootPrefix;
        try {
            String rp = root.getCanonicalPath();
            rootPrefix = rp.endsWith(File.separator) ? rp : rp + File.separator;
        } catch (IOException e) {
            return Collections.emptyList();
        }

        for (File folder : folders) {
            if (!folder.isDirectory()) {
                continue;
            }
            File[] files = folder.listFiles();
            if (files == null) {
                continue;
            }
            for (File file : files) {
                if (!file.isFile()) {
                    continue;
                }
                String name = file.getName();
                int dot = name.lastIndexOf('.');
                if (dot <= 0) {
                    continue;
                }
                String ext = name.substring(dot + 1).toLowerCase(Locale.US);
                boolean isRaw = ext.equals("arw") || ext.equals("dng");
                boolean isJpg = ext.equals("jpg") || ext.equals("jpeg");
                if (!isRaw && !isJpg) {
                    continue;
                }
                String rel;
                try {
                    String cp = file.getCanonicalPath();
                    if (!cp.startsWith(rootPrefix)) {
                        continue;
                    }
                    rel = cp.substring(rootPrefix.length()).replace('\\', '/');
                } catch (IOException e) {
                    continue;
                }
                String stem = folder.getName() + "/" + name.substring(0, dot).toUpperCase(Locale.US);
                String[] paths = byStem.get(stem);
                long[] meta = stats.get(stem);
                if (paths == null) {
                    paths = new String[2];
                    meta = new long[3];
                    byStem.put(stem, paths);
                    stats.put(stem, meta);
                }
                if (isRaw) {
                    paths[0] = rel;
                    meta[0] = file.length();
                } else {
                    paths[1] = rel;
                    meta[1] = file.length();
                }
                long mod = file.lastModified();
                if (mod > meta[2]) {
                    meta[2] = mod;
                }
            }
        }

        List<MediaPair> result = new ArrayList<MediaPair>(byStem.size());
        for (Map.Entry<String, String[]> entry : byStem.entrySet()) {
            String[] p = entry.getValue();
            long[] m = stats.get(entry.getKey());
            result.add(new MediaPair(entry.getKey(), p[0], m[0], p[1], m[1], m[2]));
        }
        Collections.sort(result, new Comparator<MediaPair>() {
            @Override
            public int compare(MediaPair a, MediaPair b) {
                int cmp = Long.compare(b.modifiedMs, a.modifiedMs);
                return cmp != 0 ? cmp : b.baseKey.compareTo(a.baseKey);
            }
        });
        if (result.size() > capped) {
            return result.subList(0, capped);
        }
        return result;
    }

    /** Serialize preview-first media pairs as JSON for the camera HTTP API. */
    public static String toJson(List<MediaPair> pairs) {
        StringBuilder sb = new StringBuilder();
        sb.append("{\"items\":[");
        for (int i = 0; i < pairs.size(); i++) {
            MediaPair p = pairs.get(i);
            if (i > 0) {
                sb.append(',');
            }
            sb.append("{\"id\":").append(quote(p.baseKey))
              .append(",\"raw\":").append(p.rawPath == null ? "null" : quote(p.rawPath))
              .append(",\"raw_bytes\":").append(p.rawBytes)
              .append(",\"preview\":").append(p.previewPath == null ? "null" : quote(p.previewPath))
              .append(",\"preview_bytes\":").append(p.previewBytes)
              .append(",\"modified_ms\":").append(p.modifiedMs)
              .append('}');
        }
        sb.append("]}");
        return sb.toString();
    }

    /** Compute lowercase hex SHA-256 of a file without modifying it (#27). */
    public static String sha256Hex(File file) throws IOException {
        try {
            java.security.MessageDigest digest = java.security.MessageDigest.getInstance("SHA-256");
            java.io.FileInputStream in = new java.io.FileInputStream(file);
            try {
                byte[] buf = new byte[64 * 1024];
                int n;
                while ((n = in.read(buf)) > 0) {
                    digest.update(buf, 0, n);
                }
            } finally {
                in.close();
            }
            byte[] hash = digest.digest();
            StringBuilder sb = new StringBuilder(hash.length * 2);
            for (int i = 0; i < hash.length; i++) {
                sb.append(String.format(Locale.US, "%02x", hash[i] & 0xff));
            }
            return sb.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IOException("SHA-256 unavailable", e);
        }
    }

    /**
     * Extract the first embedded JPEG stream (SOI FF D8 .. EOI FF D9) within the
     * first {@code maxScanBytes} of an ARW/RAW file for fast preview-first transfer (#28).
     * Returns null if no embedded JPEG preview is found.
     */
    public static byte[] extractEmbeddedJpeg(File file, int maxScanBytes) throws IOException {
        int cap = Math.min(Math.max(maxScanBytes, 1024), 4 * 1024 * 1024);
        java.io.FileInputStream in = new java.io.FileInputStream(file);
        byte[] data;
        try {
            int len = (int) Math.min(file.length(), cap);
            data = new byte[len];
            int off = 0;
            while (off < len) {
                int n = in.read(data, off, len - off);
                if (n <= 0) {
                    break;
                }
                off += n;
            }
            if (off < len) {
                byte[] trimmed = new byte[off];
                System.arraycopy(data, 0, trimmed, 0, off);
                data = trimmed;
            }
        } finally {
            in.close();
        }
        int start = -1;
        for (int i = 0; i + 2 < data.length; i++) {
            if ((data[i] & 0xff) == 0xff && (data[i + 1] & 0xff) == 0xd8 && (data[i + 2] & 0xff) == 0xff) {
                start = i;
                break;
            }
        }
        if (start < 0) {
            return null;
        }
        for (int i = start + 3; i + 1 < data.length; i++) {
            if ((data[i] & 0xff) == 0xff && (data[i + 1] & 0xff) == 0xd9) {
                int outLen = (i + 2) - start;
                byte[] out = new byte[outLen];
                System.arraycopy(data, start, out, 0, outLen);
                return out;
            }
        }
        return null;
    }

    /** Compute a stable weak ETag for a media listing so clients can skip redundant transfers (#52). */
    public static String etagFor(List<MediaPair> pairs) {
        long hash = 1469598103934665603L;
        for (int i = 0; i < pairs.size(); i++) {
            MediaPair p = pairs.get(i);
            String sig = p.baseKey + "|" + p.rawBytes + "|" + p.previewBytes + "|" + p.modifiedMs;
            for (int j = 0; j < sig.length(); j++) {
                hash ^= sig.charAt(j);
                hash *= 1099511628211L;
            }
        }
        return "W/\"" + Long.toHexString(hash) + "\"";
    }

    private static String quote(String s) {
        StringBuilder out = new StringBuilder(s.length() + 2);
        out.append('"');
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\\' || c == '"') {
                out.append('\\').append(c);
            } else if (c < 0x20) {
                out.append(String.format(Locale.US, "\\u%04x", (int) c));
            } else {
                out.append(c);
            }
        }
        out.append('"');
        return out.toString();
    }
}
