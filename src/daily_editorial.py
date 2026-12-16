"""Offline editorial plan and scene admission for the private daily reserve."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .story_engine import compile_story
from .scripture_catalog import load_catalog, require_morning_entry
from .mantra_registry import fingerprint

ROOT = Path(__file__).resolve().parents[1]
VERSION = "content-specific-v1"
ID = re.compile(r"[a-z0-9][a-z0-9_]{0,90}")
HASH = re.compile(r"[a-f0-9]{64}")
VISUAL_SOURCES = {"recorded_footage", "generated_motion", "rigged_motion"}

def read(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))

def canonical_hash(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def load_editorial_policy(root=ROOT):
    return read(root, "data/daily_editorial.json")

def editorial_catalog(cfg, root=ROOT):
    """Use only verified source text and the existing compiled story scripts."""
    if cfg.get("version") != VERSION:
        raise ValueError("Unknown daily editorial policy")
    verses, serial = {}, []
    for row in read(root, "data/verified_mantras.json"):
        if row.get("verification_status") != "verified":
            continue
        ident = row["id"]
        if not ID.fullmatch(ident) or ident in verses:
            raise ValueError("Repeated or invalid verified verse identity")
        beats = [{"id": "recitation", "text": row["sanskrit"], "citation": row["reference"]},
                 {"id": "meaning", "text": row["nepali_explanation"], "citation": row["reference"]}]
        verses[ident] = {"key": "verse_" + ident, "slot": "morning",
                          "title": row.get("title") or f'{row["source"]} {row["reference"]}',
                          "canonical_text": row["sanskrit"], "beats": beats}
    # The source-verified scripture inventory is separate from production
    # media approval. Use its existing validator and never admit held doctrine.
    for row in load_catalog(root).values():
        if row["kind"] not in {"mantra", "shloka"} or row["verification_status"] != "verified":
            continue
        if row["doctrinal_review"] == "pending":
            continue
        require_morning_entry(row)
        ident = row["id"]
        if not ID.fullmatch(ident) or ident in verses:
            raise ValueError("Repeated or invalid verified verse identity")
        if fingerprint(row["sanskrit"]) in {fingerprint(v["canonical_text"]) for v in verses.values()}:
            raise ValueError("Repeated verified verse text across catalogs")
        verses[ident] = {"key": "verse_" + ident, "slot": "morning",
                         "title": row["title"], "canonical_text": row["sanskrit"],
                         "beats": [{"id": "recitation", "text": row["sanskrit"], "citation": row["reference"]},
                                   {"id": "meaning", "text": row["nepali_explanation"], "citation": row["reference"]}]}
    seen = set()
    for story_id in cfg["story_order"]:
        if not ID.fullmatch(story_id) or story_id in seen:
            raise ValueError("Repeated or invalid story in editorial order")
        seen.add(story_id)
        story = compile_story(read(root, f"data/stories/{story_id}.json"),
                              read(root, f"data/story_plans/{story_id}.json"))
        if story["story_id"] != story_id:
            raise ValueError("Story file identity differs from editorial order")
        for episode in story["episodes"]:
            beats = []
            if episode["recap_scene"] is not None:
                beats.append({**episode["recap_scene"], "id": "recap",
                              "direction": "Use a new composition; do not reuse the previous shot file."})
            beats.extend({**s, "id": s["beat_id"]} for s in episode["scenes"])
            serial.append({"key": "story_" + episode["id"], "slot": "evening",
                           "story_id": story_id, "episode": episode["part"], "title": episode["title"],
                           "canonical_text": episode["narration_nepali"], "beats": beats})
    for material in [*verses.values(), *serial]:
        material["script_sha256"] = canonical_hash(material)
    return list(verses.values()), serial

def next_evening(serial, ordered_rows, *, allow_scheduled=False):
    """Plan a contiguous story sequence; only delivery may count verified scheduled predecessors."""
    by_key = {item["key"]: index for index, item in enumerate(serial)}
    index, pending = 0, False
    accepted = {"sent", "scheduled"} if allow_scheduled else {"sent"}
    for row in ordered_rows:
        key = row["editorial_key"]
        if not key.startswith("story_"):
            continue
        if pending or by_key.get(key) != index:
            raise ValueError("Story ledger skips/repeats an episode or needs reconciliation")
        if row["state"] not in accepted:
            pending = True
        else:
            index += 1
    return serial[index] if not pending and index < len(serial) else None

def choose(slot, ready, verses, serial, ordered_rows, *, used_verse_keys=(), allow_scheduled=False):
    if slot == "morning":
        used = set(used_verse_keys) | {r["editorial_key"] for r in ordered_rows}
        allowed = {item["key"] for item in verses} - used
    elif slot == "evening":
        episode = next_evening(serial, ordered_rows, allow_scheduled=allow_scheduled)
        allowed = {episode["key"]} if episode else set()
    else:
        raise ValueError("Unknown editorial slot")
    return next((r for r in ready if r["slot"] == slot and r["editorial_key"] in allowed), None)

def scene_hashes(receipt, material, used_hashes=()):
    """Bind a trusted semantic review to the precise script and render receipt."""
    evidence = receipt.get("daily_scene_review")
    if (not isinstance(evidence, dict) or receipt.get("slot") != material["slot"]
            or receipt.get("editorial_key") != material["key"]
            or receipt.get("canonical_text") != material["canonical_text"]
            or evidence.get("script_sha256") != material["script_sha256"]
            or not isinstance(evidence.get("reviewer"), str) or not evidence["reviewer"].strip()):
        raise ValueError("Missing review for this exact episode script")
    scenes = evidence.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < 2:
        raise ValueError("At least two reviewed content-specific scene assets are required")
    expected = [b["id"] for b in material["beats"]]
    seen, beat_order = set(used_hashes), []
    admitted = []
    for scene in scenes:
        if not isinstance(scene, dict):
            raise ValueError("Malformed scene review")
        beat, digest = scene.get("beat"), scene.get("sha256")
        if (beat not in expected or not isinstance(digest, str) or not HASH.fullmatch(digest)
                or digest in seen or scene.get("source_kind") not in VISUAL_SOURCES
                or any(scene.get(flag) is not True for flag in
                       ("matches_beat", "style_continuity", "usage_rights"))):
            raise ValueError("Scene is reused, unrelated, unreviewed, or an unsupported still effect")
        if not beat_order or beat != beat_order[-1]:
            beat_order.append(beat)
        seen.add(digest)
        admitted.append(digest)
    if beat_order != expected:
        raise ValueError("Scene order/coverage differs from the spoken story or verse")
    return admitted

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path,
                        help="Optional JSON array of trusted delivery rows for offline review only")
    opts = parser.parse_args()
    policy = read(ROOT, "data/production_style_v2.json")
    verses, serial = editorial_catalog(load_editorial_policy())
    rows = json.loads(opts.ledger.read_text()) if opts.ledger else []
    used = {r["editorial_key"] for r in rows}
    print(json.dumps({"eligible_morning_scripts": [v for v in verses if v["key"] not in used],
                      "next_evening_script": next_evening(serial, rows),
                      "story_order": [p["key"] for p in serial],
                      "render": policy["video"], "duration_limits": policy["durations_seconds"],
                      "publishing_enabled": policy["release"]["enabled"]},
                     ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
