import hashlib
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np
import tifffile

from camera_pull import download_verified
from omega_pipeline import run_mosaic_pipeline


def _encode_tiff_bytes(arr):
    buf = io.BytesIO()
    tifffile.imwrite(buf, arr, compression="zlib")
    return buf.getvalue()


def test_full_mock_camera_pull_to_pipeline(tmp_path):
    """End-to-end test: mock HTTP camera -> camera_pull.py -> omega_pipeline.py(auto_noise=True) (#98)."""
    rng = np.random.default_rng(123)
    base = np.full((64, 80), 2000.0, dtype=np.float32)
    for cy, cx, r, val in ((20, 20, 8, 3300), (42, 52, 9, 1100), (24, 62, 6, 3600)):
        cv2.circle(base, (cx, cy), r, float(val), -1)
    f0 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    files = {
        "DCIM/100MSDCF/F0.TIFF": _encode_tiff_bytes(f0),
        "DCIM/100MSDCF/F1.TIFF": _encode_tiff_bytes(f1),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            parsed = urlparse(self.path)
            rel = parse_qs(parsed.query).get("path", [""])[0]
            data = files.get(rel)
            if data is None:
                self.send_response(404)
                self.end_headers()
                return
            if parsed.path == "/api/sha256":
                body = json.dumps({"schema": 1, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/file":
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(404)
            self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        p0 = download_verified("127.0.0.1", port, "DCIM/100MSDCF/F0.TIFF", tmp_path / "f0.tiff")
        p1 = download_verified("127.0.0.1", port, "DCIM/100MSDCF/F1.TIFF", tmp_path / "f1.tiff")
        loaded = [tifffile.imread(str(p0)), tifffile.imread(str(p1))]
        out_dir = tmp_path / "processed"
        prov = run_mosaic_pipeline(loaded, out_dir, auto_noise=True, preset="balanced")
        assert prov["auto_noise"] is True
        assert prov["accepted_frame_count"] == 2
        assert (out_dir / "fused_linear.tiff").exists()
        assert (out_dir / "variance.tiff").exists()
        assert (out_dir / "provenance.json").exists()
        assert (out_dir / "REPORT.md").exists()
    finally:
        server.shutdown()
