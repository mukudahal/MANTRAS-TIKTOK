"""Verified-mantra selection and duplicate protection. No auto-generated scripture."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

def fingerprint(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    # Accent marks vary across Vedic editions; their presence must not
    # allow the same scripture text to be published again.
    normalized = "".join(
        c for c in normalized if not (
            ord(c) in (0x0951, 0x0952) or
            0x1CD0 <= ord(c) <= 0x1CFF or
            0xA8E0 <= ord(c) <= 0xA8FF
        )
    )
    normalized = re.sub(r"[\s\u0964\u0965.,;:!?\-]+", "", normalized)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def load_verified(path: str = "data/verified_mantras.json") -> list[dict]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    seen_ids, seen_text = set(), set()
    for item in items:
        required = ("id", "source", "reference", "sanskrit", "nepali_explanation", "verification_status")
        if any(not item.get(k) for k in required):
            raise ValueError("Mantra missing mandatory fields")
        if item["verification_status"] != "verified":
            raise ValueError(f"Unverified mantra: {item['id']}")
        fp = fingerprint(item["sanskrit"])
        if item["id"] in seen_ids or fp in seen_text:
            raise ValueError(f"Duplicate scripture entry: {item['id']}")
        seen_ids.add(item["id"])
        seen_text.add(fp)
    return items

def select_unused(items: list[dict], history: list[dict]) -> dict:
    blocked_ids = {h["mantra_id"] for h in history if h.get("status") not in ("released",)}
    blocked_hashes = {h["fingerprint"] for h in history if h.get("status") not in ("released",)}
    for item in items:
        if item["id"] not in blocked_ids and fingerprint(item["sanskrit"]) not in blocked_hashes:
            return item
    raise RuntimeError("No unused verified mantra remains; do not repeat.")
