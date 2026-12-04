"""Verify the frozen Stage 1 historical scan archive and split backups offline."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "data/stage1_scan_archive_index.json"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_pin(path: Path, row: dict[str, Any]) -> None:
    if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
        raise ValueError("Archive pin mismatch: " + path.name)


def verify(archive: Path, manifest: Path) -> dict[str, Any]:
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    verify_pin(archive, idx["archive"])
    verify_pin(manifest, idx["manifest"])
    report: dict[str, Any] = json.loads(manifest.read_text(encoding="utf-8"))
    if report["step_complete"] or report["production_ready"]:
        raise ValueError("Unexpected approval flag")
    pins = {r["id"]: r for r in idx["scans"]}
    if len(report["sources"]) != len(pins) or {r["id"] for r in report["sources"]} != set(pins):
        raise ValueError("Source inventory mismatch")
    total = 0
    expected = {"manifest.json"}
    with ZipFile(archive) as z:
        if z.read("manifest.json") != manifest.read_bytes():
            raise ValueError("Manifest mismatch")
        for source in report["sources"]:
            pin = pins[source["id"]]
            if (source["oldid"] != pin["oldid"] or source["source_sha1"] != pin["source_sha1"]
                    or source["production_ready"] or not source["retrieved_at"]
                    or "Public Domain Mark 1.0" not in source["license"]):
                raise ValueError("Source provenance mismatch")
            names = {pin["file"], source["id"] + ".metadata.json", source["id"] + ".rights.json"}
            if len(source["files"]) != len(names) or {r["file"] for r in source["files"]} != names:
                raise ValueError("File inventory mismatch")
            for row in source["files"]:
                name = row["file"]
                if name in expected or z.getinfo(name).file_size != row["bytes"]:
                    raise ValueError("File size or duplication mismatch")
                expected.add(name)
                raw = z.read(name)
                if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                    raise ValueError("Source file checksum mismatch")
                if name == pin["file"] and (len(raw) != pin["size"] or
                        hashlib.sha1(raw).hexdigest() != pin["source_sha1"] or
                        row["sha256"] != pin["sha256"]):
                    raise ValueError("Original scan pin mismatch")
                total += len(raw)
        if set(z.namelist()) != expected or len(z.namelist()) != len(expected):
            raise ValueError("Unexpected archive members")
    if total != idx["raw_bytes"] or len(expected) - 1 != idx["files"]:
        raise ValueError("Incorrect total")
    return {"files": len(expected) - 1, "raw_bytes": total, "stage_complete": False}


def split_archive(archive: Path, dest: Path) -> None:
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    verify_pin(archive, idx["archive"])
    dest.mkdir(parents=True, exist_ok=False)
    rows = []
    with archive.open("rb") as f:
        for n, chunk in enumerate(iter(lambda: f.read(60 * 1024 * 1024), b""), 1):
            path = dest / f"historical-scans.part{n:02d}"
            path.write_bytes(chunk)
            rows.append({"file": path.name, "bytes": len(chunk), "sha256": digest(path)})
    (dest / "parts.json").write_text(json.dumps({"archive": idx["archive"], "parts": rows}, indent=2) + "\n")
    restore_parts(dest, dest / "reconstructed.zip")
    (dest / "reconstructed.zip").unlink()


def restore_parts(parts: Path, output: Path) -> None:
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    report = json.loads((parts / "parts.json").read_text(encoding="utf-8"))
    if report["archive"] != idx["archive"] or len(report["parts"]) != 2:
        raise ValueError("Split manifest mismatch")
    created = False
    try:
        with output.open("xb") as f:
            created = True
            for n, row in enumerate(report["parts"], 1):
                if row["file"] != f"historical-scans.part{n:02d}":
                    raise ValueError("Incorrect part order")
                path = parts / row["file"]
                verify_pin(path, row)
                f.write(path.read_bytes())
        verify_pin(output, idx["archive"])
    except Exception:
        if created:
            output.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["verify", "split", "restore"])
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    a = p.parse_args()
    if a.mode == "verify":
        print(json.dumps(verify(a.first, a.second)))
    elif a.mode == "split":
        split_archive(a.first, a.second)
    else:
        restore_parts(a.first, a.second)
