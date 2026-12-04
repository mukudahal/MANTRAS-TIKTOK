"""Step 1: acquire complete selected ebook files, preserve provenance and verify offline.

Never makes publication or translation decisions. Rights-unclear sources remain
blocked; a checksum proves bytes, not scripture completeness or accuracy.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from typing import Any
from urllib.error import URLError
from zipfile import ZIP_DEFLATED, ZipFile

from .source_discovery import fetch

ROOT = Path(__file__).resolve().parents[1]
MAX_TOTAL = 100 * 1024 * 1024
ID = re.compile(r"[a-z0-9_]+")
START = re.compile(r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", re.I)
END = re.compile(r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", re.I)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def validate_text(raw: bytes) -> None:
    text = raw.decode("utf-8-sig")
    start, end = START.search(text), END.search(text)
    if len(raw) < 1000 or not start or not end or end.start() <= start.end():
        raise ValueError("Missing ebook boundaries or truncated file")


def retrieve(source: dict[str, Any], out: Path) -> dict[str, Any]:
    key = source["id"]
    if not ID.fullmatch(key):
        raise ValueError("Invalid ID")
    if source.get("policy") != "held_reference_download" or source.get("kind") != "gutenberg":
        raise ValueError("Source is not cleared for held acquisition")
    if source.get("license") != "public domain in USA":
        raise ValueError("Unreviewed edition rights")
    match = re.fullmatch(r"https://www\.gutenberg\.org/ebooks/(\d+)", source["location"])
    if not match:
        raise ValueError("Invalid ebook reference")
    number = match.group(1)
    url = f"https://www.gutenberg.org/cache/epub/{number}/pg{number}.txt"
    if source["download"] != url or source["rights_evidence"] != source["location"]:
        raise ValueError("Mismatched rights and download URLs")
    raw = b""
    for attempt in range(3):
        try:
            raw = fetch(url)
            break
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    validate_text(raw)
    path = out / f"{key}.txt"
    path.write_bytes(raw)
    return {"source_id": key, "file": path.name, "url": url,
            "source_url": source["location"], "license": source["license"],
            "license_url": source["license_url"], "rights_evidence": source["rights_evidence"],
            "edition": source["edition"], "coverage": source["coverage"],
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "sha256": digest(raw), "bytes": len(raw), "status": "held_reference",
            "production_ready": False}


def verify(bundle: Path) -> dict[str, Any]:
    with ZipFile(bundle) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or "manifest.json" not in names:
            raise ValueError("Invalid bundle inventory")
        report: dict[str, Any] = json.loads(z.read("manifest.json"))
        files = report["files"]
        expected = {"manifest.json"}
        total = 0
        for row in files:
            key = row["source_id"]
            name = row["file"]
            if not ID.fullmatch(key) or name != f"{key}.txt" or name in expected:
                raise ValueError("Invalid or duplicate file name")
            expected.add(name)
            if z.getinfo(name).file_size != row["bytes"] or row["bytes"] > 20 * 1024 * 1024:
                raise ValueError("Unexpected file size")
            raw = z.read(name)
            if digest(raw) != row["sha256"]:
                raise ValueError("Checksum mismatch")
            validate_text(raw)
            total += len(raw)
            if total > MAX_TOTAL:
                raise ValueError("Total size limit exceeded")
        if set(names) != expected or not files or total != report["total_bytes"]:
            raise ValueError("Incomplete or unexpected bundle contents")
        return report


def acquire(out: Path) -> dict[str, Any]:
    manifest = json.loads((ROOT / "data/source_discovery.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=False)
    files: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for source in manifest["sources"]:
        if source["policy"] != "held_reference_download":
            blocked.append({"source_id": source["id"], "reason": source["notes"],
                            "status": "blocked_from_import"})
            continue
        try:
            row = retrieve(source, out)
        except (URLError, TimeoutError, ValueError, OSError) as exc:
            blocked.append({"source_id": source["id"], "reason": str(exc), "status": "download_failed"})
            continue
        if sum(r["bytes"] for r in files) + row["bytes"] > MAX_TOTAL:
            (out / row["file"]).unlink()
            blocked.append({"source_id": source["id"], "reason": "Total storage bound", "status": "download_failed"})
            continue
        files.append(row)
    report = {"version": 1, "files": files, "blocked": blocked,
              "total_bytes": sum(r["bytes"] for r in files), "step_complete": False}
    (out / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not files:
        raise RuntimeError("No real sources acquired")
    bundle = out / "scripture-reference.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as z:
        z.write(out / "manifest.json", "manifest.json")
        for row in files:
            z.write(out / row["file"], row["file"])
    if verify(bundle) != report:
        raise ValueError("Manifest round-trip mismatch")
    (out / "bundle.sha256").write_text(f"{digest(bundle.read_bytes())}  {bundle.name}\n", encoding="ascii")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("acquire").add_argument("directory", type=Path)
    sub.add_parser("verify").add_argument("bundle", type=Path)
    args = parser.parse_args()
    if args.command == "acquire":
        report = acquire(args.directory)
        if any(row["status"] == "download_failed" for row in report["blocked"]):
            raise SystemExit("One or more approved downloads failed; partial bundle retained")
    else:
        print(json.dumps(verify(args.bundle), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
