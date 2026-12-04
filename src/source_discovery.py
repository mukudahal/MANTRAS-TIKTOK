"""Free source discovery and held reference acquisition; never publishes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 20 * 1024 * 1024
HOSTS = {"api.github.com", "archive.org", "www.gutenberg.org"}


def fetch(url):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc not in HOSTS:
        raise ValueError("Unapproved discovery endpoint")
    with urlopen(Request(url, headers={"User-Agent": "MANTRAS-TIKTOK-source-discovery"}), timeout=45) as r:
        final = urlsplit(r.geturl())
        if final.scheme != "https" or final.netloc not in HOSTS:
            raise ValueError("Unapproved redirect")
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Source exceeds byte limit")
    return data


def inventory(source, get=fetch):
    """Enumerate current files, never treat them as approved texts."""
    kind, loc = source["kind"], source["location"]
    if kind == "github":
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", loc):
            raise ValueError("Invalid repository")
        branch = quote(source["branch"], safe="")
        obj = json.loads(get(f"https://api.github.com/repos/{loc}/git/trees/{branch}?recursive=1"))
        if obj.get("truncated") or not isinstance(obj.get("tree"), list):
            raise ValueError("Incomplete repository inventory")
        return [{"path": x["path"], "sha": x["sha"], "size": x.get("size"),
                 "status": "held"} for x in obj["tree"]
                if x["type"] == "blob" and Path(x["path"]).suffix.lower() in
                {".json", ".xml", ".tei", ".txt", ".md", ".pdf", ".epub", ".csv"}]
    if kind == "archive":
        if not re.fullmatch(r"[\w.-]+", loc):
            raise ValueError("Invalid archive ID")
        obj = json.loads(get(f"https://archive.org/metadata/{loc}"))
        if not isinstance(obj.get("files"), list):
            raise ValueError("Archive inventory unavailable")
        return [{"path": x["name"], "size": x.get("size"), "status": "held"}
                for x in obj["files"] if Path(x["name"]).suffix.lower() in
                {".txt", ".pdf", ".epub", ".xml", ".json"}]
    return [{"url": loc, "status": "held"}]


def acquire_reference(source, dest, get=fetch):
    """Only explicitly reviewed reference download; no translation or release."""
    if (source.get("policy") != "held_reference_download" or source.get("kind") != "gutenberg"
            or source.get("license") != "public domain in USA"):
        raise ValueError("Source is not cleared for held acquisition")
    url = source["download"]
    if not re.fullmatch(r"https://www\.gutenberg\.org/cache/epub/\d+/pg\d+\.txt", url):
        raise ValueError("Expected Gutenberg plaintext URL")
    raw = get(url)
    text = raw.decode("utf-8-sig")
    if len(text) < 1000 or "PROJECT GUTENBERG" not in text.upper():
        raise ValueError("Not an expected Gutenberg text")
    if not re.fullmatch(r"[a-z0-9_]+", source["id"]):
        raise ValueError("Invalid source ID")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    digest = sha256(raw).hexdigest()
    path = dest / f"{source['id']}-{digest}.txt"
    path.write_bytes(raw)
    record = {"source_id": source["id"], "source_url": source["location"],
              "download_url": url, "edition": source["edition"], "license": source["license"],
              "sha256": digest, "bytes": len(raw), "file": path.name,
              "status": "held_reference", "publication_ready": False}
    path.with_suffix(".json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", help="Optional source ID; default discovers all registered sources")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--acquire-reference", action="store_true")
    args = p.parse_args()
    manifest = json.loads((ROOT / "data/source_discovery.json").read_text(encoding="utf-8"))
    selected = [s for s in manifest["sources"] if not args.source or s["id"] == args.source]
    if not selected:
        p.error("Unknown source")
    if args.acquire_reference and (not args.source or len(selected) != 1):
        p.error("Acquire requires one explicit source")
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for source in selected:
        try:
            records = (acquire_reference(source, args.output) if args.acquire_reference
                       else inventory(source))
            results.append({"source_id": source["id"], "records": records})
        except Exception as exc:
            results.append({"source_id": source["id"], "error": type(exc).__name__, "status": "held"})
    (args.output / "inventory.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    if all("error" in item for item in results):
        raise SystemExit("No source operation succeeded")


if __name__ == "__main__":
    main()
