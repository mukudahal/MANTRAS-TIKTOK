"""Step 1 supplemental acquisition, pinned CC BY Sanskrit corpus; no publishing."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile
from typing import Any
import time

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / "data/step1_vedic_pins.json"
MAX_TOTAL = 128 * 1024 * 1024


def load() -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads(PIN.read_text(encoding="utf-8"))
    if cfg["source"] != "OliverHellwig/sanskrit" or cfg["license"] != "CC-BY-4.0":
        raise ValueError("Unreviewed source")
    paths = [r["path"] for r in cfg["files"]]
    if len(paths) != len(set(paths)) or sum(r["bytes"] for r in cfg["files"]) > MAX_TOTAL:
        raise ValueError("Bad pinned inventory")
    for p in paths:
        if not p.startswith("dcs/data/conllu/") or ".." in p.split("/") or "\\" in p:
            raise ValueError("Unsafe path")
    return cfg


def blob(raw: bytes) -> str:
    return sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def check(row: dict[str, Any], raw: bytes) -> None:
    if len(raw) != row["bytes"] or blob(raw) != row["git_blob_sha1"]:
        raise ValueError("Source pin mismatch: " + row["path"])
    if row["path"].endswith(".conllu") and b"\t" not in raw:
        if not raw.startswith(b"## text:") or any(line and not line.startswith(b"#") for line in raw.splitlines()):
            raise ValueError("Invalid corpus file: " + row["path"])
    if row["path"].endswith("readme.md") and b"CC BY 4.0" not in raw:
        raise ValueError("Missing license evidence")


def fetch_one(cfg: dict[str, Any], row: dict[str, Any], dest: Path) -> dict[str, Any]:
    url = f"https://raw.githubusercontent.com/{cfg['source']}/{cfg['commit']}/" + quote(row["path"], safe="/")
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "MANTRAS-TIKTOK-archive/1"}), timeout=45) as r:
                if r.geturl() != url:
                    raise ValueError("Unexpected redirect")
                raw = r.read(row["bytes"] + 1)
            check(row, raw)
            path = dest / row["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            return {**row, "url": url, "sha256": sha256(raw).hexdigest(),
                    "content_status": "source_gap" if row["path"].endswith(".conllu") and b"\t" not in raw else "held_reference",
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "license": cfg["license"], "license_url": cfg["license_url"],
                    "rights_evidence": cfg["rights_evidence"], "attribution": cfg["attribution"]}
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def verify(archive: Path) -> dict[str, Any]:
    cfg = load()
    expected = {r["path"]: r for r in cfg["files"]}
    with ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or set(names) != set(expected) | {"manifest.json"}:
            raise ValueError("Archive inventory mismatch")
        report: dict[str, Any] = json.loads(z.read("manifest.json"))
        records = {r["path"]: r for r in report["files"]}
        if set(records) != set(expected) or len(records) != len(report["files"]):
            raise ValueError("Manifest inventory mismatch")
        for p, pin in expected.items():
            row = records[p]
            if z.getinfo(p).file_size != pin["bytes"]:
                raise ValueError("ZIP size mismatch")
            raw = z.read(p)
            check(pin, raw)
            if (row["sha256"] != sha256(raw).hexdigest() or row["license"] != cfg["license"]
                    or row["rights_evidence"] != cfg["rights_evidence"] or row["git_blob_sha1"] != pin["git_blob_sha1"]
                    or row["bytes"] != pin["bytes"] or not row["retrieved_at"]
                    or row["content_status"] != ("source_gap" if p.endswith(".conllu") and b"\t" not in raw else "held_reference")):
                raise ValueError("Manifest provenance mismatch")
        if report["total_bytes"] != sum(r["bytes"] for r in expected.values()):
            raise ValueError("Total size mismatch")
    return report


def acquire(dest: Path) -> None:
    cfg = load()
    dest.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda row: fetch_one(cfg, row, dest), cfg["files"]))
    report = {"files": rows, "groups": cfg["groups"], "source_commit": cfg["commit"],
              "total_bytes": sum(r["bytes"] for r in rows), "source_gaps": [r["path"] for r in rows if r["content_status"] == "source_gap"], "production_ready": False}
    (dest / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    archive = dest / "vedic-supplement.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        z.write(dest / "manifest.json", "manifest.json")
        for row in rows:
            z.write(dest / row["path"], row["path"])
    verify(archive)
    (dest / "bundle.sha256").write_text(sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n")
    print(json.dumps({"files": len(rows), "total_bytes": report["total_bytes"], "groups": cfg["groups"], "source_gaps": len(report["source_gaps"])}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["acquire", "verify"])
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.mode == "acquire":
        acquire(args.path)
    else:
        result = verify(args.path)
        print(json.dumps({"files": len(result["files"]), "total_bytes": result["total_bytes"]}))
