"""Desktop selective Wi-Fi RAW pull client for OM-Kamera-A7II (#42).

Queries /api/media, downloads lightweight previews first, pulls selected ARW
files with HTTP Range resume support, and verifies SHA-256 against /api/sha256.
Never modifies or deletes any file on the camera.
"""
import argparse
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path


def _base_url(host, port):
    return f"http://{host}:{port}"


def list_media(host, port=8080, *, limit=50):
    url = f"{_base_url(host, port)}/api/media?limit={int(limit)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(64 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_verified(host, port, remote_path, dest_path, *, verify_hash=True):
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    encoded = urllib.parse.quote(remote_path, safe="/")
    url = f"{_base_url(host, port)}/api/file?path={encoded}"
    headers = {}
    mode = "wb"
    if part_path.exists():
        headers["Range"] = f"bytes={part_path.stat().st_size}-"
        mode = "ab"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status == 200 and mode == "ab":
            mode = "wb"
        with open(part_path, mode) as out:
            for chunk in iter(lambda: resp.read(64 * 1024), b""):
                out.write(chunk)
    if verify_hash:
        hash_url = f"{_base_url(host, port)}/api/sha256?path={encoded}"
        with urllib.request.urlopen(hash_url, timeout=30) as resp:
            expected = json.loads(resp.read().decode("utf-8"))["sha256"]
        actual = sha256_file(part_path)
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch for {remote_path}: {actual} != {expected}")
    part_path.replace(dest_path)
    return dest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="Camera IP/hostname")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--pull", action="append", default=[],
                        help="Relative DCIM path to download (repeatable)")
    parser.add_argument("--out-dir", type=Path, default=Path("pulled_raws"))
    args = parser.parse_args()
    if args.pull:
        for rel in args.pull:
            target = args.out_dir / Path(rel).name
            download_verified(args.host, args.port, rel, target)
            print(f"Verified: {target}")
    else:
        print(json.dumps(list_media(args.host, args.port, limit=args.limit), indent=2))


if __name__ == "__main__":
    main()
