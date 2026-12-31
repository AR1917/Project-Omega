package com.github.ronyx2.omkamera;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLDecoder;
import java.util.HashMap;
import java.util.Map;

/**
 * Small HTTP server for debugging and remote control over WLAN while the app runs.
 * Every connection gets its own short-lived thread, so live view frames and commands do not block each other.
 */
public class DebugServer {
    public static final int PORT = 8080;

    public static final class Request {
        public final String method;
        public final String path;
        public final Map<String, String> query;
        /** Header names in lower case */
        public final Map<String, String> headers;
        /** Request body as UTF-8 text, empty for GET */
        public final String body;

        Request(String method, String path, Map<String, String> query, Map<String, String> headers, String body) {
            this.method = method;
            this.path = path;
            this.query = query;
            this.headers = headers;
            this.body = body;
        }

        private Map<String, String> form;

        /** Query parameter or, for a form POST, a field of the body (passwords stay out of URLs) */
        public String param(String name) {
            String v = query.get(name);
            if (v != null) {
                return v;
            }
            if (form == null) {
                form = new java.util.HashMap<String, String>();
                String type = header("content-type");
                if (body != null && body.length() > 0 && type != null && type.contains("form-urlencoded")) {
                    for (String pair : body.split("&")) {
                        int i = pair.indexOf('=');
                        try {
                            String k = java.net.URLDecoder.decode(i < 0 ? pair : pair.substring(0, i), "UTF-8");
                            String val = i < 0 ? "" : java.net.URLDecoder.decode(pair.substring(i + 1), "UTF-8");
                            form.put(k, val);
                        } catch (java.io.UnsupportedEncodingException ignored) {
                        }
                    }
                }
            }
            return form.get(name);
        }

        public String header(String name) {
            return headers.get(name.toLowerCase());
        }
    }

    public static final class Response {
        public final int code;
        public final String type;
        public final byte[] body;
        /** Streamed instead of body (large files from the card) */
        public final java.io.File file;
        /** Optional extra HTTP response headers (e.g., ETag, Retry-After) */
        public final Map<String, String> headers;

        public Response(int code, String type, byte[] body) {
            this(code, type, body, null, new HashMap<String, String>());
        }

        public Response(java.io.File file) {
            this(200, "application/octet-stream", new byte[0], file, new HashMap<String, String>());
        }

        private Response(int code, String type, byte[] body, java.io.File file, Map<String, String> headers) {
            this.code = code;
            this.type = type;
            this.body = body;
            this.file = file;
            this.headers = headers;
        }

        /** Return a copy of this response with an additional header (strips CR/LF for safety). */
        public Response withHeader(String name, String value) {
            Map<String, String> next = new HashMap<String, String>(this.headers);
            if (name != null && value != null) {
                next.put(name.replace("\r", "").replace("\n", ""),
                        value.replace("\r", "").replace("\n", ""));
            }
            return new Response(this.code, this.type, this.body, this.file, next);
        }

        public static Response text(int code, String type, String body) {
            try {
                return new Response(code, type + "; charset=utf-8", body.getBytes("UTF-8"));
            } catch (Exception e) {
                return new Response(500, "text/plain", new byte[0]);
            }
        }
    }

    /** Answers a request; null means "not found". Called on a server thread. */
    public interface Provider {
        Response handle(Request request);
    }

    public static final int MAX_CONCURRENT_REQUESTS = 8;

    private final Provider provider;
    private ServerSocket server;
    private java.util.concurrent.ExecutorService workers;

    public DebugServer(Provider provider) {
        this.provider = provider;
    }

    public synchronized boolean isRunning() {
        return server != null;
    }

    public synchronized void start() {
        startOnPort(PORT);
    }

    synchronized int localPort() {
        return server == null ? -1 : server.getLocalPort();
    }

    public synchronized void startLocalOnly(int port) {
        startOnPort(port, true);
    }

    synchronized void startOnPort(int port) {
        startOnPort(port, false);
    }

    private synchronized void startOnPort(int port, boolean loopbackOnly) {
        if (server != null) {
            return;
        }
        try {
            server = loopbackOnly
                    ? new ServerSocket(port, 50, java.net.InetAddress.getByName("127.0.0.1"))
                    : new ServerSocket(port);
        } catch (Throwable t) {
            Log.error("debug server start", t);
            server = null;
            return;
        }
        workers = java.util.concurrent.Executors.newFixedThreadPool(MAX_CONCURRENT_REQUESTS,
                new java.util.concurrent.ThreadFactory() {
                    @Override
                    public Thread newThread(Runnable r) {
                        Thread t = new Thread(r, "debug-request");
                        t.setDaemon(true);
                        return t;
                    }
                });
        final ServerSocket s = server;
        final java.util.concurrent.ExecutorService pool = workers;
        Thread accept = new Thread(new Runnable() {
            @Override
            public void run() {
                while (!s.isClosed()) {
                    try {
                        final Socket socket = s.accept();
                        pool.execute(new Runnable() {
                            @Override
                            public void run() {
                                handle(socket);
                            }
                        });
                    } catch (Throwable t) {
                        if (!s.isClosed()) {
                            Log.error("debug server", t);
                        }
                    }
                }
            }
        }, "debug-server");
        accept.setDaemon(true);
        accept.start();
        Log.info("debug server on port " + PORT);
    }

    public synchronized void stop() {
        if (server == null) {
            return;
        }
        try {
            server.close();
        } catch (Throwable ignored) {
        }
        if (workers != null) {
            workers.shutdownNow();
            workers = null;
        }
        server = null;
        Log.info("debug server stopped");
    }

    /** One header line in ISO-8859-1 without the line break, null at the end of the stream */
    private static String readLine(InputStream in) throws java.io.IOException {
        ByteArrayOutputStream line = new ByteArrayOutputStream();
        int c;
        while ((c = in.read()) >= 0) {
            if (c == '\n') {
                break;
            }
            if (c != '\r') {
                line.write(c);
            }
            if (line.size() > 16 * 1024) {
                break;
            }
        }
        if (c < 0 && line.size() == 0) {
            return null;
        }
        return line.toString("ISO-8859-1");
    }

    private void handle(Socket socket) {
        try {
            socket.setSoTimeout(5000);
            InputStream in = new BufferedInputStream(socket.getInputStream());
            String line = readLine(in);
            String method = "GET";
            String target = "/";
            if (line != null) {
                String[] parts = line.split(" ");
                if (parts.length >= 2) {
                    method = parts[0];
                    target = parts[1];
                }
            }
            Map<String, String> headers = new HashMap<String, String>();
            String h;
            while ((h = readLine(in)) != null && h.length() > 0) {
                int colon = h.indexOf(':');
                if (colon > 0) {
                    headers.put(h.substring(0, colon).trim().toLowerCase(), h.substring(colon + 1).trim());
                }
            }
            String body = "";
            int length = 0;
            try {
                length = Integer.parseInt(headers.containsKey("content-length") ? headers.get("content-length") : "0");
            } catch (NumberFormatException ignored) {
            }
            if (length > 0 && length < 1024 * 1024) {
                byte[] buf = new byte[length];
                int read = 0;
                while (read < length) {
                    int n = in.read(buf, read, length - read);
                    if (n < 0) {
                        break;
                    }
                    read += n;
                }
                body = new String(buf, 0, read, "UTF-8");
            }
            String path = target;
            Map<String, String> query = new HashMap<String, String>();
            int q = target.indexOf('?');
            if (q >= 0) {
                path = target.substring(0, q);
                for (String pair : target.substring(q + 1).split("&")) {
                    int eq = pair.indexOf('=');
                    if (eq > 0) {
                        query.put(URLDecoder.decode(pair.substring(0, eq), "UTF-8"), URLDecoder.decode(pair.substring(eq + 1), "UTF-8"));
                    } else if (pair.length() > 0) {
                        query.put(URLDecoder.decode(pair, "UTF-8"), "");
                    }
                }
            }
            Response r;
            try {
                r = provider.handle(new Request(method, path, query, headers, body));
            } catch (Throwable t) {
                Log.error("debug handler " + path, t);
                r = Response.text(500, "text/plain", "Fehler: " + t);
            }
            if (r == null) {
                r = Response.text(404, "text/plain", "nicht gefunden\n");
            }
            // Open the file before the header goes out: a file still open for writing
            // (e.g. a running time-lapse log) is refused by the card ("resource busy")
            java.io.FileInputStream fin = null;
            long rangeStart = 0L;
            long rangeLength = -1L;
            long totalFileLen = 0L;
            int statusCode = r.code;
            String extraHeaders = "";
            if (r.file != null) {
                totalFileLen = r.file.length();
                rangeLength = totalFileLen;
                String rangeHeader = headers.get("range");
                if (rangeHeader != null && rangeHeader.startsWith("bytes=")) {
                    String spec = rangeHeader.substring(6).trim();
                    int dash = spec.indexOf('-');
                    if (dash >= 0) {
                        try {
                            long sPos = dash > 0 ? Long.parseLong(spec.substring(0, dash)) : 0L;
                            long ePos = (dash + 1 < spec.length())
                                    ? Long.parseLong(spec.substring(dash + 1))
                                    : totalFileLen - 1L;
                            if (sPos >= 0L && ePos >= sPos && ePos < totalFileLen) {
                                rangeStart = sPos;
                                rangeLength = ePos - sPos + 1L;
                                statusCode = 206;
                                extraHeaders = "Content-Range: bytes " + sPos + "-" + ePos + "/" + totalFileLen + "\r\n";
                            }
                        } catch (NumberFormatException ignored) {
                        }
                    }
                }
                try {
                    fin = new java.io.FileInputStream(r.file);
                    if (rangeStart > 0L) {
                        long skipped = 0L;
                        while (skipped < rangeStart) {
                            long s = fin.skip(rangeStart - skipped);
                            if (s <= 0L) {
                                break;
                            }
                            skipped += s;
                        }
                    }
                } catch (java.io.IOException e) {
                    if (fin != null) {
                        try { fin.close(); } catch (Throwable ignored) {}
                        fin = null;
                    }
                    r = Response.text(503, "text/plain", "file currently busy, retry shortly\n");
                    statusCode = r.code;
                    extraHeaders = "";
                }
            }
            OutputStream out = socket.getOutputStream();
            String reason = statusCode == 200 ? "OK" : statusCode == 206 ? "Partial Content"
                    : statusCode == 202 ? "Accepted" : statusCode == 304 ? "Not Modified"
                    : statusCode == 400 ? "Bad Request" : statusCode == 401 ? "Unauthorized"
                    : statusCode == 403 ? "Forbidden" : statusCode == 404 ? "Not Found"
                    : statusCode == 429 ? "Too Many Requests"
                    : statusCode == 503 ? "Service Unavailable" : "Error";
            StringBuilder customHeaders = new StringBuilder();
            for (Map.Entry<String, String> entry : r.headers.entrySet()) {
                customHeaders.append(entry.getKey()).append(": ").append(entry.getValue()).append("\r\n");
            }
            long contentLength = fin != null ? rangeLength : r.body.length;
            String head = "HTTP/1.0 " + statusCode + " " + reason + "\r\n"
                    + "Content-Type: " + r.type + "\r\n"
                    + "Content-Length: " + contentLength + "\r\n"
                    + (r.file != null ? "Accept-Ranges: bytes\r\n" : "")
                    + extraHeaders
                    + customHeaders.toString()
                    + "Cache-Control: no-store\r\n"
                    + "Connection: close\r\n\r\n";
            out.write(head.getBytes("UTF-8"));
            boolean isHead = "HEAD".equalsIgnoreCase(method);
            if (fin != null) {
                try {
                    if (!isHead) {
                        byte[] buf = new byte[64 * 1024];
                        long remaining = rangeLength;
                        while (remaining > 0L) {
                            int toRead = (int) Math.min(buf.length, remaining);
                            int n = fin.read(buf, 0, toRead);
                            if (n <= 0) {
                                break;
                            }
                            out.write(buf, 0, n);
                            remaining -= n;
                        }
                    }
                } finally {
                    fin.close();
                }
            } else if (!isHead) {
                out.write(r.body);
            }
            out.flush();
        } catch (Throwable t) {
            Log.error("debug request", t);
        } finally {
            try {
                socket.close();
            } catch (Throwable ignored) {
            }
        }
    }
}
