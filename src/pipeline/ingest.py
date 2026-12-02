"""Task 2 - ingest: download source file atomically and record size + sha256."""
import hashlib, json, os, requests
from .common import raw_file, path


def sha256(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def _manifest_path(cfg):
    return path(cfg, "evidence") / "manifest.json"


def _load_manifest(cfg):
    p = _manifest_path(cfg)
    return json.loads(p.read_text()) if p.exists() else {}


def _save_manifest(cfg, m):
    p = _manifest_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(m, indent=2, sort_keys=True))


def ingest_file(cfg, url, dest):
    """Download url -> dest. Skips if dest exists and is non-empty. Atomic via .part + rename."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    action = "skipped_exists"
    if not (dest.exists() and dest.stat().st_size > 0):
        tmp = dest.with_name(dest.name + ".part")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        expected = int(r.headers.get("content-length", -1))
        if expected >= 0 and tmp.stat().st_size != expected:
            tmp.unlink()
            raise IOError(f"incomplete download {url}: got {tmp.stat().st_size}, expected {expected}")
        os.replace(tmp, dest)  # atomic: a half-downloaded file never looks complete
        action = "downloaded"
    info = {"url": url, "file": str(dest.relative_to(path(cfg, 'raw').parent.parent)),
            "bytes": dest.stat().st_size, "sha256": sha256(dest)}
    m = _load_manifest(cfg)
    prev = m.get(dest.name)
    info["checksum_changed"] = bool(prev and prev["sha256"] != info["sha256"])
    m[dest.name] = info
    _save_manifest(cfg, m)
    return action, info


def ingest_batch(cfg, taxi_type, batch_id):
    url = f"{cfg['base_url']}/trip-data/{taxi_type}_tripdata_{batch_id}.parquet"
    return ingest_file(cfg, url, raw_file(cfg, taxi_type, batch_id))


def ingest_zone_lookup(cfg):
    return ingest_file(cfg, cfg["zone_lookup_url"], path(cfg, "raw") / "taxi_zone_lookup.csv")
