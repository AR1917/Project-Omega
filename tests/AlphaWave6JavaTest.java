package com.github.ronyx2.omkamera;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

public final class AlphaWave6JavaTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    private static String sendRaw(int port, String rawRequest) throws Exception {
        try (Socket socket = new Socket("127.0.0.1", port)) {
            socket.setSoTimeout(3000);
            OutputStream out = socket.getOutputStream();
            out.write(rawRequest.getBytes(StandardCharsets.ISO_8859_1));
            out.flush();
            InputStream in = socket.getInputStream();
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            byte[] chunk = new byte[4096];
            int n;
            while ((n = in.read(chunk)) >= 0) {
                buf.write(chunk, 0, n);
            }
            return buf.toString("UTF-8");
        }
    }

    public static void main(String[] args) throws Exception {
        final File tmpFile = File.createTempFile("omega_loop_", ".bin");
        try (FileOutputStream fos = new FileOutputStream(tmpFile)) {
            fos.write("0123456789ABCDEF".getBytes(StandardCharsets.US_ASCII));
        }

        DebugServer server = new DebugServer(new DebugServer.Provider() {
            @Override
            public DebugServer.Response handle(DebugServer.Request r) {
                if (r.path.equals("/media")) {
                    String etag = "W/\"abc123\"";
                    if (etag.equals(r.header("if-none-match"))) {
                        return DebugServer.Response.text(304, "text/plain", "").withHeader("ETag", etag);
                    }
                    return DebugServer.Response.text(200, "application/json", "{\"items\":[]}").withHeader("ETag", etag);
                }
                if (r.path.equals("/file")) {
                    return new DebugServer.Response(tmpFile);
                }
                if (r.path.equals("/limit")) {
                    return DebugServer.Response.text(429, "application/json", AlphaErrorCatalog.json(AlphaErrorCatalog.RATE_LIMITED))
                            .withHeader("Retry-After", "1");
                }
                return null;
            }
        });

        server.startOnPort(0);
        int port = server.localPort();
        check(port > 0, "ephemeral port bound");
        try {
            // 1. GET with ETag
            String rGet = sendRaw(port, "GET /media HTTP/1.0\r\nHost: localhost\r\n\r\n");
            check(rGet.startsWith("HTTP/1.0 200 OK"), "GET returns 200");
            check(rGet.contains("ETag: W/\"abc123\""), "ETag header emitted");
            check(rGet.endsWith("{\"items\":[]}"), "GET body intact");

            // 2. Conditional GET -> 304 Not Modified
            String r304 = sendRaw(port, "GET /media HTTP/1.0\r\nIf-None-Match: W/\"abc123\"\r\n\r\n");
            check(r304.startsWith("HTTP/1.0 304 Not Modified"), "If-None-Match returns 304");
            check(r304.contains("ETag: W/\"abc123\""), "304 keeps ETag header");

            // 3. HTTP Range 206 Partial Content
            String rRange = sendRaw(port, "GET /file HTTP/1.0\r\nRange: bytes=4-7\r\n\r\n");
            check(rRange.startsWith("HTTP/1.0 206 Partial Content"), "Range returns 206");
            check(rRange.contains("Content-Range: bytes 4-7/16"), "Content-Range accurate");
            check(rRange.endsWith("4567"), "Range payload matches bytes 4-7");

            // 4. HTTP HEAD omits body while keeping Content-Length
            String rHead = sendRaw(port, "HEAD /file HTTP/1.0\r\n\r\n");
            check(rHead.startsWith("HTTP/1.0 200 OK"), "HEAD returns 200");
            check(rHead.contains("Content-Length: 16"), "HEAD keeps Content-Length");
            check(rHead.endsWith("\r\n\r\n"), "HEAD omits body");

            // 5. HTTP 429 with Retry-After
            String r429 = sendRaw(port, "GET /limit HTTP/1.0\r\n\r\n");
            check(r429.startsWith("HTTP/1.0 429 Too Many Requests"), "429 reason accurate");
            check(r429.contains("Retry-After: 1"), "Retry-After header emitted");

            System.out.println("AlphaWave6JavaTest passed");
        } finally {
            server.stop();
            tmpFile.delete();
        }
    }
}
