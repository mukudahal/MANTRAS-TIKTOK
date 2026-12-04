"""Step 1: acquire complete selected ebook files, preserve provenance and verify offline.

Never makes publication or translation decisions. Rights-unclear sources remain
blocked; a checksum proves bytes, not scripture completeness or accuracy.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import time
import subprocess
import tempfile
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from .source_discovery import fetch

ROOT = Path(__file__).resolve().parents[1]
MAX_TOTAL = 256 * 1024 * 1024
MAX_FILE = 40 * 1024 * 1024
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
    if source.get("mirror"):
        return retrieve_mirror(source, out, number)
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


def validate_mirror(raw: bytes) -> None:
    if len(raw) < 1000 or b"project gutenberg" not in raw.lower():
        raise ValueError("Not a recognizable archived ebook")


def retrieve_mirror(source: dict[str, Any], out: Path, number: str) -> dict[str, Any]:
    pin = source["mirror"]
    if (not re.fullmatch(r"GITenberg/[A-Za-z0-9_-]+_" + number, pin["repo"])
            or not re.fullmatch(r"[0-9a-f]{40}", pin["commit"])
            or not re.fullmatch(number + r"(?:-[08])?\.txt", pin["path"])
            or not 0 < pin["size"] <= MAX_FILE):
        raise ValueError("Invalid mirror pin")
    url = f"https://raw.githubusercontent.com/{pin['repo']}/{pin['commit']}/{pin['path']}"
    with urlopen(Request(url, headers={"User-Agent": "MANTRAS-TIKTOK-source-preserve"}), timeout=90) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected mirror redirect")
        raw = response.read(pin["size"] + 1)
    blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    if len(raw) != pin["size"] or blob != pin["git_blob_sha1"]:
        raise ValueError("Pinned ebook mirror blob mismatch")
    validate_mirror(raw)
    path = out / f"{source['id']}.txt"
    path.write_bytes(raw)
    return {"source_id": source["id"], "file": path.name, "url": url,
            "source_url": source["location"], "license": source["license"],
            "license_url": source["license_url"], "rights_evidence": source["rights_evidence"],
            "edition": source["edition"], "coverage": source["coverage"],
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "sha256": digest(raw),
            "bytes": len(raw), "git_blob_sha1": blob, "format": "gutenberg_pinned",
            "status": "held_reference", "production_ready": False}


def validate_dcs(raw: bytes) -> None:
    text = raw.decode("utf-8")
    if not text.startswith("# id = ") or "\t" not in text or len(raw) < 1000:
        raise ValueError("Unexpected DCS parse data")


def retrieve_dcs(source: dict[str, Any], entry: dict[str, Any], out: Path) -> dict[str, Any]:
    if (source["location"] != "ambuda-org/dcs" or source["license"] != "CC-BY-4.0"
            or not re.fullmatch(r"[0-9a-f]{40}", source["commit"])
            or not re.fullmatch(r"[a-z]+\.txt", entry["path"])
            or not 0 < entry["size"] <= MAX_FILE):
        raise ValueError("Invalid DCS pin or rights")
    url = f"https://raw.githubusercontent.com/ambuda-org/dcs/{source['commit']}/{entry['path']}"
    with urlopen(Request(url, headers={"User-Agent": "MANTRAS-TIKTOK-source-preserve"}), timeout=90) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected DCS redirect")
        raw = response.read(entry["size"] + 1)
    blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    if len(raw) != entry["size"] or blob != entry["git_blob_sha1"]:
        raise ValueError("Pinned DCS source blob mismatch")
    validate_dcs(raw)
    key = "ambuda_dcs_" + Path(entry["path"]).stem
    path = out / f"{key}.txt"
    path.write_bytes(raw)
    return {"source_id": key, "file": path.name, "url": url,
            "source_url": "https://github.com/ambuda-org/dcs", "license": source["license"],
            "license_url": source["license_url"], "rights_evidence": source["rights_evidence"],
            "edition": source["edition"], "coverage": "Pinned complete parse file; textual completeness unverified",
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "sha256": digest(raw),
            "bytes": len(raw), "git_blob_sha1": blob, "format": "dcs_parse",
            "status": "held_reference", "production_ready": False}


COLLECTIONS = {"anvaya_gita": ("cancelei-org/anvaya-gita", "CC0-1.0"),
               "dharmicdata_samaveda": ("bhavykhatri/DharmicData", "ODbL-1.0; underlying Griffith 1895 English public domain"),
               "griffith_rigveda": ("SanonRa/rigveda-text", "CC-BY-SA-3.0; MIT curation; underlying Griffith 1896 public domain") }


def retrieve_collection(source: dict[str, Any], out: Path) -> list[dict[str, Any]]:
    if COLLECTIONS.get(source["id"]) != (source["location"], source["license"]):
        raise ValueError("Unreviewed collection")
    if not re.fullmatch(r"[0-9a-f]{40}", source["commit"]):
        raise ValueError("Invalid collection pin")
    rows: list[dict[str, Any]] = []
    payloads: dict[str, bytes] = {}
    for entry in source["files"]:
        original = entry["path"]
        if (not re.fullmatch(r"[A-Za-z0-9_./-]+", original) or ".." in original.split("/")
                or original.startswith("/") or not 0 < entry["size"] <= MAX_FILE):
            raise ValueError("Unsafe collection file")
        url = f"https://raw.githubusercontent.com/{source['location']}/{source['commit']}/{original}"
        with urlopen(Request(url, headers={"User-Agent": "MANTRAS-TIKTOK-source-preserve"}), timeout=60) as response:
            if response.geturl() != url:
                raise ValueError("Unexpected collection redirect")
            raw = response.read(entry["size"] + 1)
        blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        if len(raw) != entry["size"] or blob != entry["git_blob_sha1"]:
            raise ValueError("Collection blob mismatch")
        if original in payloads:
            raise ValueError("Duplicate collection path")
        payloads[original] = raw
        key = source["id"] + "_" + re.sub(r"[^a-z0-9]+", "_", original.lower()).strip("_")
        ext = ".json" if original.endswith(".json") else ".txt"
        rows.append({"source_id": key, "file": key + ext, "collection": source["id"],
                     "original_path": original, "url": url,
                     "source_url": "https://github.com/" + source["location"],
                     "license": source["license"], "license_url": source["license_url"],
                     "rights_evidence": source["rights_evidence"], "edition": source["edition"],
                     "coverage": source["coverage"], "retrieved_at": datetime.now(timezone.utc).isoformat(),
                     "sha256": digest(raw), "bytes": len(raw), "git_blob_sha1": blob,
                     "format": "collection_pin", "status": "held_reference", "production_ready": False})
    validate_collection(source["id"], payloads)
    for row in rows:
        (out / row["file"]).write_bytes(payloads[row["original_path"]])
    return rows


PURANA_COUNTS = {"agni-purana":383,"brahma-purana":246,"brahmanda-purana":156,"brahmavaivarta-purana":276,"bhavishya-purana":585,"padma-purana":693,"varaha-purana":218,"narada-purana":207,"matsya-purana":291,"linga-purana":163,"kurma-purana":99,"kalki-purana":35,"vamana-purana":96,"shiva-purana":457,"garuda-purana":318,"markandeya-purana":133,"devi-mahatmya":13,"vishnu-purana":126,"bhagavata":335}
PURANA_REPO = "tiwari91/hindi-library"
PURANA_LICENSE = "CC-BY-SA-4.0 transcription and apparatus; underlying ancient Sanskrit public domain; Dutt 1896 English public domain"


def validate_purana_files(payloads: dict[str, bytes]) -> None:
    expected = {"README.md", "data/library.json"}
    library = json.loads(payloads["data/library.json"])
    known_books = {b["id"]: b for b in library["books"]}
    for book, count in PURANA_COUNTS.items():
        base = f"data/{book}/"
        index_path = base + "index.json"
        expected.add(index_path)
        chapters = json.loads(payloads[index_path])["chapters"]
        if len(chapters) != count or len({c["file"] for c in chapters}) != count:
            raise ValueError(f"Chapter inventory mismatch: {book}")
        if book not in known_books or not known_books[book]["sources"]:
            raise ValueError(f"Missing book provenance: {book}")
        for c in chapters:
            if not re.fullmatch(r"[0-9-]+\.json", c["file"]):
                raise ValueError("Invalid chapter path")
            path = base + c["file"]
            expected.add(path)
            chapter = json.loads(payloads[path])
            if chapter["n"] != c["n"] or not isinstance(chapter["items"], list):
                raise ValueError(f"Chapter data mismatch: {path}")
    if set(payloads) != expected:
        raise ValueError("Unexpected or missing Purana archive files")


def retrieve_git_books(source: dict[str, Any], out: Path) -> list[dict[str, Any]]:
    if (source["location"] != PURANA_REPO or source["license"] != PURANA_LICENSE
            or source["books"] != PURANA_COUNTS or not re.fullmatch(r"[0-9a-f]{40}", source["commit"])):
        raise ValueError("Unreviewed Purana collection")
    commit = source["commit"]
    selected = ["README.md", "data/library.json"] + [f"data/{b}" for b in PURANA_COUNTS]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(["git", "init", "-q", str(work)], check=True)
        subprocess.run(["git", "-C", str(work), "fetch", "--depth=1", "--no-tags",
                        "https://github.com/" + PURANA_REPO + ".git", commit], check=True, timeout=360)
        fetched = subprocess.check_output(["git", "-C", str(work), "rev-parse", "FETCH_HEAD"], text=True).strip()
        if fetched != commit:
            raise ValueError("Source commit mismatch")
        listing = subprocess.check_output(["git", "-C", str(work), "ls-tree", "-rl", commit, "--", *selected], text=True)
        pins = {}
        for line in listing.splitlines():
            meta, path = line.split("\t", 1)
            mode, kind, blob, size_text = meta.split()
            if kind != "blob" or mode != "100644" or not re.fullmatch(r"[A-Za-z0-9_./-]+", path):
                raise ValueError("Unexpected Git object")
            pins[path] = (blob, int(size_text))
        if sum(v[1] for v in pins.values()) > MAX_TOTAL:
            raise ValueError("Purana collection too large")
        archive = work / "selected.zip"
        subprocess.run(["git", "-C", str(work), "archive", "--format=zip", "-o", str(archive),
                        commit, "--", *selected], check=True, timeout=180)
        with ZipFile(archive) as z:
            paths = [x.filename for x in z.infolist() if not x.is_dir()]
            if set(paths) != set(pins) or len(paths) != len(pins):
                raise ValueError("Git archive inventory mismatch")
            payloads = {p: z.read(p) for p in paths}
        validate_purana_files(payloads)
        rows = []
        for original, raw in payloads.items():
            blob, size = pins[original]
            if len(raw) != size or sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() != blob:
                raise ValueError("Purana Git blob mismatch")
            key = source["id"] + "_" + re.sub(r"[^a-z0-9]+", "_", original.lower()).strip("_")
            name = key + (".json" if original.endswith(".json") else ".txt")
            url = f"https://raw.githubusercontent.com/{PURANA_REPO}/{commit}/{original}"
            rows.append({"source_id": key, "file": name, "collection": source["id"], "original_path": original,
                         "url": url, "source_url": "https://github.com/" + PURANA_REPO,
                         "license": source["license"], "license_url": source["license_url"],
                         "rights_evidence": source["rights_evidence"], "edition": source["edition"],
                         "coverage": source["coverage"], "retrieved_at": datetime.now(timezone.utc).isoformat(),
                         "sha256": digest(raw), "bytes": len(raw), "git_blob_sha1": blob,
                         "format": "collection_pin", "status": "held_reference", "production_ready": False})
        for row in rows:
            (out / row["file"]).write_bytes(payloads[row["original_path"]])
        return rows


def validate_collection(collection: str, payloads: dict[str, bytes]) -> None:
    if collection == "anvaya_gita":
        expected = {"LICENSE", "README.md"} | {f"bhagavad-gita/ch-{n:02d}.json" for n in range(1, 19)}
        if set(payloads) != expected:
            raise ValueError("Incomplete Gita edition")
        refs = set()
        for n in range(1, 19):
            chapter = json.loads(payloads[f"bhagavad-gita/ch-{n:02d}.json"])
            if chapter["chapter"] != n:
                raise ValueError("Wrong Gita chapter")
            for verse in chapter["verses"]:
                ref = verse["ref"]
                if ref in refs or not verse["devanagari"].strip():
                    raise ValueError("Duplicate or empty Gita verse")
                refs.add(ref)
        if len(refs) != 701:
            raise ValueError("Gita edition count mismatch")
    elif collection == "dharmicdata_samaveda":
        if set(payloads) != {"LICENSE.txt", "Samaveda/README.md", "Samaveda/Samaveda.json", "Samaveda/samaveda_validation_report.md"}:
            raise ValueError("Incomplete Samaveda edition")
        verses = json.loads(payloads["Samaveda/Samaveda.json"])["verses"]
        if [v["id"] for v in verses] != [f"SV-{n:06d}" for n in range(1, 1795)] or any(not v["text"].strip() for v in verses):
            raise ValueError("Samaveda verse count or ID mismatch")
    elif collection == "griffith_rigveda":
        if not {"rigveda.txt", "LICENSE", "README.md", "SOURCES.md"} <= set(payloads):
            raise ValueError("Missing Rigveda provenance")
        text = payloads["rigveda.txt"].decode("utf-8")
        if re.findall(r"^MANDALA (\d+)\s*$", text, re.M) != [str(n) for n in range(1, 11)]:
            raise ValueError("Rigveda mandala structure mismatch")
    elif collection == "hindi_library_puranas":
        validate_purana_files(payloads)
    else:
        raise ValueError("Unknown collection")


def verify(bundle: Path) -> dict[str, Any]:
    with ZipFile(bundle) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or "manifest.json" not in names:
            raise ValueError("Invalid bundle inventory")
        report: dict[str, Any] = json.loads(z.read("manifest.json"))
        files = report["files"]
        expected = {"manifest.json"}
        total = 0
        collections: dict[str, dict[str, bytes]] = {}
        for row in files:
            key = row["source_id"]
            name = row["file"]
            if not ID.fullmatch(key) or name not in (f"{key}.txt", f"{key}.json") or name in expected:
                raise ValueError("Invalid or duplicate file name")
            expected.add(name)
            if z.getinfo(name).file_size != row["bytes"] or row["bytes"] > MAX_FILE:
                raise ValueError("Unexpected file size")
            raw = z.read(name)
            if digest(raw) != row["sha256"]:
                raise ValueError("Checksum mismatch")
            if row.get("format") == "dcs_parse":
                validate_dcs(raw)
                if sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() != row["git_blob_sha1"]:
                    raise ValueError("Git blob mismatch")
            elif row.get("format") == "collection_pin":
                if sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() != row["git_blob_sha1"]:
                    raise ValueError("Collection blob mismatch")
                group = collections.setdefault(row["collection"], {})
                if row["original_path"] in group:
                    raise ValueError("Repeated original collection path")
                group[row["original_path"]] = raw
            elif row.get("format") == "gutenberg_pinned":
                validate_mirror(raw)
                if sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() != row["git_blob_sha1"]:
                    raise ValueError("Git blob mismatch")
            else:
                validate_text(raw)
            total += len(raw)
            if total > MAX_TOTAL:
                raise ValueError("Total size limit exceeded")
        if set(names) != expected or not files or total != report["total_bytes"]:
            raise ValueError("Incomplete or unexpected bundle contents")
        for collection, payloads in collections.items():
            validate_collection(collection, payloads)
        return report


def acquire(out: Path) -> dict[str, Any]:
    manifest = json.loads((ROOT / "data/source_discovery.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=False)
    files: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for source in manifest["sources"]:
        if source["policy"] in {"held_pinned_collection", "held_git_books"}:
            try:
                rows = (retrieve_git_books(source, out) if source["policy"] == "held_git_books"
                        else retrieve_collection(source, out))
                if sum(r["bytes"] for r in files + rows) > MAX_TOTAL:
                    for row in rows:
                        (out / row["file"]).unlink()
                    raise ValueError("Total storage bound")
                files.extend(rows)
            except (URLError, TimeoutError, ValueError, OSError, subprocess.SubprocessError) as exc:
                blocked.append({"source_id": source["id"], "reason": str(exc), "status": "download_failed"})
            continue
        if source["policy"] == "held_dcs_download":
            for entry in source["files"]:
                try:
                    row = retrieve_dcs(source, entry, out)
                    if sum(r["bytes"] for r in files) + row["bytes"] > MAX_TOTAL:
                        (out / row["file"]).unlink()
                        raise ValueError("Total storage bound")
                    files.append(row)
                except (URLError, TimeoutError, ValueError, OSError) as exc:
                    blocked.append({"source_id": source["id"], "file": entry["path"],
                                    "reason": str(exc), "status": "download_failed"})
            continue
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
    print(json.dumps({"files": len(files), "total_bytes": report["total_bytes"], "blocked": blocked}, ensure_ascii=False, indent=2))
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
        result = verify(args.bundle)
        print(json.dumps({"files": len(result["files"]), "total_bytes": result["total_bytes"], "blocked": len(result.get("blocked", []))}))


if __name__ == "__main__":
    main()
