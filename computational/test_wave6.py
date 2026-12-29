import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import cv2
import numpy as np

from camera_pull import list_media_cached
from omega_pipeline import run_mosaic_pipeline


def test_camera_pull_etag_304():
    etag = 'W/"wave6"'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.end_headers()
                return
            body = json.dumps({"items": []}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("ETag", etag)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        data, recv_etag, not_mod = list_media_cached("127.0.0.1", port)
        assert not not_mod and recv_etag == etag and data == {"items": []}

        data2, recv_etag2, not_mod2 = list_media_cached("127.0.0.1", port, etag=recv_etag)
        assert not_mod2 and data2 is None and recv_etag2 == etag
    finally:
        server.shutdown()


def test_pipeline_exports_snr_heatmap(tmp_path):
    rng = np.random.default_rng(73)
    base = np.full((64, 80), 2000.0, dtype=np.float32)
    for cy, cx, r, val in ((20, 20, 8, 3300), (42, 52, 9, 1100)):
        cv2.circle(base, (cx, cy), r, float(val), -1)
    f0 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    out = tmp_path / "snr_run"
    prov = run_mosaic_pipeline((f0, f1), out, noise_dn=6.0)
    assert prov["snr_tiff"] == "snr.tiff"
    assert (out / "snr.tiff").exists()
