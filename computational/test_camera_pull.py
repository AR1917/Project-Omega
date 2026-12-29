import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
import pytest

from camera_pull import download_verified, group_bursts, list_media
from omega_pipeline import run_mosaic_pipeline


def _start_mock_camera(payload_bytes, *, corrupt_hash=False, served_hash_override=None):
    real_hash = hashlib.sha256(payload_bytes).hexdigest()
    served_hash = served_hash_override or ("0" * 64 if corrupt_hash else real_hash)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            if parsed.path == "/api/media":
                body = json.dumps({
                    "items": [
                        {"id": "100MSDCF/DSC00001", "raw": "DCIM/100MSDCF/DSC00001.ARW",
                         "raw_bytes": len(payload_bytes), "preview": None, "modified_ms": 1000},
                        {"id": "100MSDCF/DSC00002", "raw": "DCIM/100MSDCF/DSC00002.ARW",
                         "raw_bytes": len(payload_bytes), "preview": None, "modified_ms": 2500},
                        {"id": "100MSDCF/DSC00003", "raw": "DCIM/100MSDCF/DSC00003.ARW",
                         "raw_bytes": len(payload_bytes), "preview": None, "modified_ms": 15000},
                    ]
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/sha256":
                body = json.dumps({"sha256": served_hash, "bytes": len(payload_bytes)}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/file":
                if qs.get("path", [""])[0] != "DCIM/100MSDCF/DSC00001.ARW":
                    self.send_response(404)
                    self.end_headers()
                    return
                rng = self.headers.get("Range")
                if rng and rng.startswith("bytes="):
                    start = int(rng.split("=")[1].split("-")[0])
                    chunk = payload_bytes[start:]
                    self.send_response(206)
                    self.send_header("Content-Range", f"bytes {start}-{len(payload_bytes)-1}/{len(payload_bytes)}")
                    self.send_header("Content-Length", str(len(chunk)))
                    self.end_headers()
                    self.wfile.write(chunk)
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload_bytes)))
                self.end_headers()
                self.wfile.write(payload_bytes)
                return
            self.send_response(404)
            self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, server.server_address[1]


def test_camera_pull_mock_server_resume_and_hash(tmp_path):
    payload = b"RAWDATA-" * 100
    server, port = _start_mock_camera(payload)
    try:
        listing = list_media("127.0.0.1", port)
        groups = group_bursts(listing["items"], max_gap_ms=3000)
        assert len(groups) == 2 and len(groups[0]) == 2

        dest = tmp_path / "DSC00001.ARW"
        tag = hashlib.sha256(b"DCIM/100MSDCF/DSC00001.ARW").hexdigest()[:8]
        part = tmp_path / f".DSC00001.ARW.{tag}.part"
        part.write_bytes(payload[:120])  # simulate interrupted download
        out = download_verified("127.0.0.1", port, "DCIM/100MSDCF/DSC00001.ARW", dest)
        assert out.read_bytes() == payload
        assert not part.exists()
    finally:
        server.shutdown()


def test_camera_pull_rejects_corrupt_sha256(tmp_path):
    payload = b"ARWBYTES" * 20
    server, port = _start_mock_camera(payload, corrupt_hash=True)
    try:
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            download_verified("127.0.0.1", port, "DCIM/100MSDCF/DSC00001.ARW", tmp_path / "bad.ARW")
        tag = hashlib.sha256(b"DCIM/100MSDCF/DSC00001.ARW").hexdigest()[:8]
        assert not (tmp_path / f".bad.ARW.{tag}.part").exists()
    finally:
        server.shutdown()


def test_camera_pull_recovers_from_stale_part_after_hash_failure(tmp_path):
    payload = b"FRESH-RAW-" * 80
    server, port = _start_mock_camera(payload)
    try:
        dest = tmp_path / "fresh.ARW"
        tag = hashlib.sha256(b"DCIM/100MSDCF/DSC00001.ARW").hexdigest()[:8]
        part = tmp_path / f".fresh.ARW.{tag}.part"
        part.write_bytes(b"STALE-OLD-FILE-" * 8)  # same length prefix, wrong bytes
        out = download_verified("127.0.0.1", port, "DCIM/100MSDCF/DSC00001.ARW", dest)
        assert out.read_bytes() == payload
        assert not part.exists()
    finally:
        server.shutdown()


def test_camera_pull_rejects_malformed_camera_hash(tmp_path):
    payload = b"ARWBYTES" * 20
    server, port = _start_mock_camera(payload, served_hash_override="not-a-sha256")
    try:
        with pytest.raises(ValueError, match="Invalid camera SHA-256"):
            download_verified("127.0.0.1", port, "DCIM/100MSDCF/DSC00001.ARW", tmp_path / "bad.ARW")
        tag = hashlib.sha256(b"DCIM/100MSDCF/DSC00001.ARW").hexdigest()[:8]
        assert not (tmp_path / f".bad.ARW.{tag}.part").exists()
    finally:
        server.shutdown()


def test_omega_pipeline_end_to_end(tmp_path):
    rng = np.random.default_rng(77)
    base = np.full((96, 128), 2000.0)
    f0 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    f1 = np.clip(base + rng.normal(0, 6.0, base.shape), 0, 16382).astype(np.uint16)
    prov = run_mosaic_pipeline((f0, f1), tmp_path / "out", white=16383, noise_dn=6.0)
    assert prov["schema"] == 1
    assert prov["input_frame_count"] == 2
    assert (tmp_path / "out" / "fused_linear.tiff").exists()
    assert (tmp_path / "out" / "provenance.json").exists()
    assert (tmp_path / "out" / "REPORT.md").exists()
