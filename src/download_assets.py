"""Fetch only specifically documented CC0/permissioned media from allowlisted hosts."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import requests
from .config import ROOT
from .media import read_licenses, VALID_RIGHTS

MAX_ASSET_BYTES = 30 * 1024 * 1024
HOSTS = {"upload.wikimedia.org"}

def fetch_asset(relative_path: str, registry=None, session=None):
    p = Path(relative_path)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Unsafe path")
    # Owner retired the old photographic background, even if cached or licensed.
    if p.as_posix() == "assets/backgrounds/himalaya_sunrise.jpg":
        raise PermissionError("Retired graphic: never download or reuse")
    registry = registry if registry is not None else read_licenses()
    meta = registry.get(p.as_posix())
    if not meta or meta.get("license") not in VALID_RIGHTS:
        raise PermissionError("Asset missing licensing approval")
    url = meta.get("url", "")
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS:
        raise ValueError("Only allowlisted public-domain file hosts are supported")
    target = ROOT / p
    if target.is_file() and target.stat().st_size > 0:
        # Prefer a committed, correctly licensed local source file.
        # This avoids Wikimedia 429 responses from shared GitHub runner IPs.
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".part")
    client = session or requests
    try:
        with client.get(url, timeout=45, stream=True, allow_redirects=False,
                        headers={"User-Agent": "MANTRAS-TIKTOK/1.0 (licensed-media-fetcher)"}) as resp:
            if resp.status_code == 429:
                raise RuntimeError(
                    "Wikimedia rate-limited the GitHub runner (429). "
                    f"Upload the approved CC0 asset to {relative_path} in the private repo; "
                    "the next run will use that local file without network access."
                )
            resp.raise_for_status()
            length = resp.headers.get("content-length")
            if length and int(length) > MAX_ASSET_BYTES:
                raise ValueError("Asset is too large")
            digest = hashlib.sha256()
            size = 0
            with temp.open("wb") as output:
                for chunk in resp.iter_content(chunk_size=128 * 1024):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > MAX_ASSET_BYTES:
                        raise ValueError("Asset exceeded size allowance")
                    digest.update(chunk)
                    output.write(chunk)
            if size < 1024:
                raise ValueError("Downloaded file is unexpectedly small")
            if meta.get("sha256") and meta["sha256"] != digest.hexdigest():
                raise ValueError("Asset hash mismatch")
            temp.replace(target)
            return target
    finally:
        temp.unlink(missing_ok=True)

def prepare(mantra):
    chant = fetch_asset(mantra["chant_file"])
    photo = fetch_asset(mantra["background_file"])
    music = fetch_asset(mantra["music_file"]) if mantra.get("music_file") else None
    return chant, photo, music
