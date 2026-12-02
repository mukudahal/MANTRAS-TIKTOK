"""Source-verified editorial inventory, separate from approved production media."""

import argparse
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from .config import ROOT
from .mantra_registry import fingerprint

CATALOG = Path("data/scripture_catalog.json")
KINDS = {"mantra", "shloka", "story"}


def _text(obj: dict, field: str) -> str:
    value = obj.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid {field}")
    return value


def _url(obj: dict, field: str) -> None:
    url = urlsplit(_text(obj, field))
    if url.scheme != "https" or not url.hostname or url.username is not None:
        raise ValueError(f"{field} must be a public HTTPS citation")


def _phrases(entry: dict, field: str) -> list[str]:
    values = entry.get(field)
    if not isinstance(values, list) or len(values) < 2:
        raise ValueError(f"Need at least two {field}")
    if any(not isinstance(value, str) or not re.search(r"[\u0904-\u0939]", value)
           for value in values):
        raise ValueError(f"{field} must contain Devanagari text")
    return values


def load_catalog(root: Path = ROOT) -> dict[str, dict]:
    doc = json.loads((root / CATALOG).read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("version") != 1:
        raise ValueError("Unsupported scripture catalog schema")
    if not isinstance(doc.get("sources"), dict) or not isinstance(doc.get("entries"), list):
        raise ValueError("Unsupported scripture catalog schema")
    sources = doc["sources"]
    for source in sources.values():
        for field in ("work", "edition", "attribution", "license"):
            _text(source, field)
        for field in ("source_url", "license_url"):
            _url(source, field)

    entries = {}
    passages, fingerprints = set(), set()
    for entry in doc["entries"]:
        ident = _text(entry, "id")
        if not re.fullmatch(r"[a-z0-9_]+", ident) or ident in entries:
            raise ValueError(f"Invalid or duplicate entry id: {ident}")
        source_id = _text(entry, "source_id")
        if source_id not in sources:
            raise ValueError(f"{ident}: unknown source edition")
        source = sources[source_id]
        for field in ("title", "reference", "category", "nepali_explanation"):
            _text(entry, field)
        _url(entry, "scripture_evidence")
        if entry.get("kind") not in KINDS or entry.get("verification_status") not in {"pending", "verified"}:
            raise ValueError(f"{ident}: invalid kind or text verification status")
        review = entry.get("doctrinal_review")
        if review not in {"not_required", "pending", "approved"}:
            raise ValueError(f"{ident}: invalid doctrinal review status")
        if review == "approved":
            _text(entry, "doctrinal_reviewer")
            _text(entry, "doctrinal_reviewed_at")
        if entry["kind"] == "story":
            if entry.get("original_retelling") is not True:
                raise ValueError(f"{ident}: story must be labelled as an original retelling")
        else:
            lines = _phrases(entry, "lines")
            if len(lines) != len(_phrases(entry, "meaning_lines")):
                raise ValueError(f"{ident}: each Sanskrit phrase needs a Nepali meaning")
            text = _text(entry, "sanskrit")
            iast = _text(entry, "iast")
            if not any(ch.isalpha() for ch in iast) or any(
                ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN ")
                for ch in iast
            ):
                raise ValueError(f"{ident}: IAST must use Latin script")
            if "".join(lines).replace(" ", "") != text.replace(" ", ""):
                raise ValueError(f"{ident}: phrases differ from cited verse text")
            normalized_ref = "".join(
                str(unicodedata.decimal(ch)) if ch.isdecimal() else ch
                for ch in entry["reference"] if not ch.isspace()
            )
            passage = (source["work"].strip().casefold(), normalized_ref)
            digest = fingerprint(text)
            if passage in passages or digest in fingerprints:
                raise ValueError(f"{ident}: duplicate source passage or text")
            passages.add(passage)
            fingerprints.add(digest)
        entries[ident] = {**entry, "source": source["work"], "provenance": source}
    return entries


def require_morning_entry(entry: dict) -> None:
    if entry["kind"] not in {"mantra", "shloka"} or entry["verification_status"] != "verified":
        raise ValueError(f"{entry['id']}: verified mantra or shloka required")
    if entry["doctrinal_review"] == "pending":
        raise PermissionError(f"{entry['id']}: doctrinal review is pending")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", help="Show a specific inventory entry and its provenance")
    args = parser.parse_args()
    entries = load_catalog()
    if args.id:
        if args.id not in entries:
            parser.error(f"unknown catalog id: {args.id}")
        result = entries[args.id]
    else:
        verified = [entry for entry in entries.values() if entry["kind"] != "story"
                    and entry["verification_status"] == "verified"]
        holds = sum(entry["doctrinal_review"] == "pending" for entry in verified)
        result = {
            "text_verified_morning_entries": len(verified),
            "eligible_for_media_preparation": len(verified) - holds,
            "pending_doctrinal_review": holds,
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
