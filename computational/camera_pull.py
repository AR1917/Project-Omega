"""Desktop selective Wi-Fi RAW pull client for OM-Kamera-A7II (#42).

Queries /api/media metadata (optionally grouped into bursts), pulls selected ARW
files with HTTP Range resume support, and verifies SHA-256 against /api/sha256.
Never modifies or deletes any file on the camera.
"""
import argparse
import hashlib
import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def _base_url(host, port):
    return f"http://{host}:{port}"


def list_media(host, port=8080, *, limit=50):
    url = f"{_base_url(host, port)}/api/media?limit={int(limit)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_media_cached(host, port=8080, *, limit=50, etag=None):
    """Fetch /api/media with optional If-None-Match; returns (payload_or_None, etag, not_modified) (#74)."""
    import urllib.error

    url = f"{_base_url(host, port)}/api/media?limit={int(limit)}"
    headers = {"If-None-Match": etag} if etag else {}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8")), resp.headers.get("ETag"), False
    except urllib.error.HTTPError as err:
        if err.code == 304:
            return None, err.headers.get("ETag") or etag, True
        raise


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(64 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_hash(digest):
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Invalid camera SHA-256")
    return digest


def _camera_hash(host, port, remote_path):
    encoded = urllib.parse.quote(remote_path, safe="/")
    with urllib.request.urlopen(f"{_base_url(host, port)}/api/sha256?path={encoded}", timeout=30) as resp:
        digest = json.loads(resp.read())["sha256"]
    return _validate_hash(digest)


def verify_local(host, port, remote_path, local_path):
    if sha256_file(local_path) != _retry(lambda: _camera_hash(host, port, remote_path)):
        raise ValueError(f"SHA-256 mismatch for {remote_path}")
    return Path(local_path)


def _retry(operation):
    for attempt in range(4):
        try:
            return operation()
        except urllib.error.HTTPError as exc:
            if exc.code != 503 or attempt == 3:
                raise
            wait = exc.headers.get("Retry-After", "")
            delay = min(30, max(2**attempt, int(wait))) if wait.isdecimal() else 2**attempt
        except (TimeoutError, urllib.error.URLError) as exc:
            reason = getattr(exc, "reason", exc)
            if not isinstance(reason, (TimeoutError, socket.timeout)) or attempt == 3:
                raise
            delay = 2**attempt
        time.sleep(delay)


def download_verified(host, port, remote_path, dest_path, *, verify_hash=True):
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tag = hashlib.sha256(remote_path.encode("utf-8")).hexdigest()[:8]
    part_path = dest_path.parent / f".{dest_path.name}.{tag}.part"
    encoded = urllib.parse.quote(remote_path, safe="/")
    url = f"{_base_url(host, port)}/api/file?path={encoded}"

    for hash_attempt in range(2):
        resumed = part_path.exists() and part_path.stat().st_size > 0
        for attempt in range(2):
            headers = {}
            mode = "wb"
            offset = 0
            if part_path.exists():
                offset = part_path.stat().st_size
                if offset:
                    headers["Range"] = f"bytes={offset}-"
                    mode = "ab"
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    if resp.status == 206:
                        cr = resp.headers.get("Content-Range", "")
                        if not cr.startswith(f"bytes {offset}-"):
                            part_path.unlink(missing_ok=True)
                            if attempt == 0:
                                continue
                            raise ValueError(f"Invalid Content-Range {cr!r} for offset {offset}")
                    elif resp.status == 200 and mode == "ab":
                        mode = "wb"
                    with open(part_path, mode) as out:
                        for chunk in iter(lambda: resp.read(64 * 1024), b""):
                            out.write(chunk)
                break
            except urllib.error.HTTPError as err:
                if err.code == 416 and attempt == 0:
                    part_path.unlink(missing_ok=True)
                    continue
                raise

        if not verify_hash:
            break
        hash_url = f"{_base_url(host, port)}/api/sha256?path={encoded}"
        with urllib.request.urlopen(hash_url, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        try:
            expected = _validate_hash(payload.get("sha256"))
        except ValueError:
            part_path.unlink(missing_ok=True)
            raise
        actual = sha256_file(part_path)
        if actual == expected:
            break
        part_path.unlink(missing_ok=True)
        if resumed and hash_attempt == 0:
            # A stale or corrupt resume prefix can pass Content-Range checks
            # while producing a mismatched hash; retry once from byte zero.
            continue
        raise ValueError(f"SHA-256 mismatch for {remote_path}: {actual} != {expected}")
    part_path.replace(dest_path)
    return dest_path


def group_bursts(items, *, max_gap_ms=3000):
    """Group media index items by filesystem mtime delta (modified_ms, not EXIF capture time) (#11)."""
    if not items:
        return []
    ordered = sorted(items, key=lambda item: item.get("modified_ms", 0))
    groups = [[ordered[0]]]
    for item in ordered[1:]:
        prev_ms = groups[-1][-1].get("modified_ms", 0)
        if item.get("modified_ms", 0) - prev_ms <= max_gap_ms:
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


def _safe_relative_dest(out_dir, remote_path):
    """Preserve DCIM subfolder hierarchy without flattening collisions (#10)."""
    rel = Path(remote_path.lstrip("/"))
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Unsafe remote path: {remote_path}")
    return Path(out_dir) / rel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="Camera IP/hostname")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--group-bursts", action="store_true",
                        help="Group returned media entries by filesystem mtime delta (modified_ms)")
    parser.add_argument("--pull", action="append", default=[],
                        help="Relative DCIM path to download (repeatable)")
    parser.add_argument("--out-dir", type=Path, default=Path("pulled_raws"))
    parser.add_argument("--verify-only", action="store_true", help="Verify local --pull files without downloading")
    args = parser.parse_args()
    if args.verify_only and not args.pull:
        parser.error("--verify-only requires --pull paths")
    if args.pull:
        for rel in args.pull:
            target = _safe_relative_dest(args.out_dir, rel)
            if args.verify_only:
                verify_local(args.host, args.port, rel, target)
            else:
                _retry(lambda: download_verified(args.host, args.port, rel, target))
            print(f"Verified: {target}")
    else:
        listing = list_media(args.host, args.port, limit=args.limit)
        if args.group_bursts:
            print(json.dumps({"bursts": group_bursts(listing.get("items", []))}, indent=2))
        else:
            print(json.dumps(listing, indent=2))


if __name__ == "__main__":
    main()
