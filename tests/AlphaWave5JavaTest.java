package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.charset.StandardCharsets;

public final class AlphaWave5JavaTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) throws Exception {
        // #52/#60 Response.withHeader strips CR/LF and preserves original response immutably
        DebugServer.Response base = DebugServer.Response.text(429, "application/json", AlphaErrorCatalog.json(AlphaErrorCatalog.RATE_LIMITED));
        DebugServer.Response withHdr = base.withHeader("Retry-After", "1\r\nX-Injected: bad");
        check(!base.headers.containsKey("Retry-After"), "base response remains immutable");
        check("1X-Injected: bad".equals(withHdr.headers.get("Retry-After")), "CRLF stripped from header value");

        // #83 AlphaSafeWrite safely overwrites existing file atomically
        File tmpDir = File.createTempFile("omega_w5_", "");
        tmpDir.delete();
        tmpDir.mkdirs();
        try {
            File target = new File(tmpDir, "cfg.yaml");
            AlphaSafeWrite.writeAtomic(target, "name: v1\n".getBytes(StandardCharsets.UTF_8), 0L);
            AlphaSafeWrite.writeAtomic(target, "name: v2-updated\n".getBytes(StandardCharsets.UTF_8), 0L);
            check(target.length() == "name: v2-updated\n".length(), "atomic overwrite updates file cleanly");
            check(!new File(tmpDir, ".cfg.yaml.tmp").exists(), "temp file cleaned up after overwrite");
        } finally {
            File[] kids = tmpDir.listFiles();
            if (kids != null) {
                for (File k : kids) {
                    k.delete();
                }
            }
            tmpDir.delete();
        }

        System.out.println("AlphaWave5JavaTest passed");
    }
}
