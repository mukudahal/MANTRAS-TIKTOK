"""Acquire individually rights-reviewed historical/CC source editions, held only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from .step1_vedic_supplement import blob

ROOT = Path(__file__).resolve().parents[1]


def pins() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = json.loads((ROOT / "data/step1_edition_pins.json").read_text())["files"]
    for r in rows:
        if not re.fullmatch(r"[a-z0-9_]+", r["id"]) or not re.fullmatch(r"[0-9a-f]{40}", r["commit"]):
            raise ValueError("Invalid edition pin")
        if r["url"] != f"https://raw.githubusercontent.com/{r['repo']}/{r['commit']}/{r['path']}":
            raise ValueError("Unpinned download URL")
        if r["license"] not in {"CC-BY-SA-3.0", "CC-BY-SA-4.0", "Public domain in US"}:
            raise ValueError("Unapproved rights")
        if not 0 < r["bytes"] <= 50 * 1024 * 1024:
            raise ValueError("Edition size exceeds limit")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate edition")
    return rows


def validate(row: dict[str, Any], raw: bytes) -> dict[str, Any]:
    if len(raw) != row["bytes"] or blob(raw) != row["git_blob_sha1"]:
        raise ValueError("Pinned edition integrity failed")
    if row["path"].endswith(".xml"):
        # No DTD or external entity processing.
        if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
            raise ValueError("Unexpected external XML declarations")
        root = ET.fromstring(raw)
        ns = {"t": "http://www.tei-c.org/ns/1.0"}
        header = root.find("t:teiHeader", ns)
        if header is None or not any(
            row["license_url"].split("://", 1)[1] in v
            for el in header.iter() for v in el.attrib.values()
        ):
            raise ValueError("Source license missing")
        return {"tei": True, "verse_groups": len(root.findall(".//t:lg", ns)),
                "chapter_elements": sum(1 for e in root.findall(".//t:div", ns)
                                        if e.get("type") == "chapter")}
    s = raw.decode("utf-8")
    if "publication_year: 1904" not in s or "status: public_domain" not in s:
        raise ValueError("Missing historical edition metadata")
    # Record a source marker, not a verse-by-verse accuracy claim.
    matches = re.findall(r"(?im)^\s*CANTO\s+XXXVII\b[^\n]*", s)
    if not matches:
        raise ValueError("Historical chapter XXXVII marker not found")
    return {"chapter_37_marker_count": len(matches), "ocr_unverified": True}


def verify(path: Path) -> dict[str, Any]:
    expected = {r["id"]: r for r in pins()}
    with ZipFile(path) as z:
        report: dict[str, Any] = json.loads(z.read("manifest.json"))
        rows = report["files"]
        names = {"manifest.json"}
        if len(rows) != len(expected) or {r["id"] for r in rows} != set(expected):
            raise ValueError("Edition inventory mismatch")
        for row in rows:
            pin = expected[row["id"]]
            if any(row.get(k) != v for k, v in pin.items()):
                raise ValueError("Provenance mismatch")
            name = row["id"] + Path(pin["path"]).suffix
            names.add(name)
            if row["file"] != name or z.getinfo(name).file_size != pin["bytes"]:
                raise ValueError("Edition archive size mismatch")
            raw = z.read(name)
            if (sha256(raw).hexdigest() != row["sha256"] or validate(pin, raw) != row["structure"]
                    or not row["retrieved_at"]):
                raise ValueError("Archive integrity mismatch")
        if set(z.namelist()) != names or len(z.namelist()) != len(names):
            raise ValueError("Unexpected archive members")
        if report["total_bytes"] != sum(r["bytes"] for r in rows):
            raise ValueError("Total bytes mismatch")
    return report


def acquire(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in pins():
        with urlopen(Request(row["url"], headers={"User-Agent": "MANTRAS-TIKTOK-step1"}), timeout=120) as r:
            if r.geturl() != row["url"]:
                raise ValueError("Unexpected redirect")
            raw = r.read(row["bytes"] + 1)
        structure = validate(row, raw)
        name = row["id"] + Path(row["path"]).suffix
        (out / name).write_bytes(raw)
        rows.append({**row, "file": name, "sha256": sha256(raw).hexdigest(),
                     "retrieved_at": datetime.now(timezone.utc).isoformat(),
                     "structure": structure, "status": "held_reference"})
    report = {"version": 1, "files": rows, "total_bytes": sum(r["bytes"] for r in rows),
              "production_ready": False}
    (out / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    archive = out / "historical-editions.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        z.write(out / "manifest.json", "manifest.json")
        for row in rows:
            z.write(out / row["file"], row["file"])
    verify(archive)
    (out / "bundle.sha256").write_text(sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["acquire", "verify"])
    p.add_argument("path", type=Path)
    a = p.parse_args()
    if a.mode == "acquire":
        acquire(a.path)
    else:
        print(json.dumps(verify(a.path), ensure_ascii=False, indent=2))
