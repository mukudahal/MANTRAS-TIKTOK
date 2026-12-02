"""Library builder: turns chant recordings + a verse list into reviewable catalog entries.

Never sets a human approval flag. `promote` refuses until a person has reviewed
the chant and confirmed the verse text, then adds the entry to the verified catalog.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageStat

from .chant_gate import audio_duration, sha256_file
from .config import ROOT
from .dual_automation import persist_json
from .mantra_registry import fingerprint, load_verified
from .scripture_catalog import CATALOG, load_catalog, require_morning_entry

AUDIO = (".ogg", ".mp3", ".wav", ".m4a", ".flac")
IMAGES = (".jpg", ".jpeg", ".png")
NEED = ("id", "title", "source", "reference", "sanskrit", "lines", "meaning_lines", "scripture_evidence")
PRODUCTION_FIELDS = ("chant_review_file", "scene_images", "narration_files")
CATALOG_FIELDS = (
    "id", "kind", "source", "source_id", "reference", "scripture_evidence",
    "title", "category", "sanskrit", "iast", "lines", "meaning_lines",
    "nepali_explanation", "provenance",
)


def _plain(text: str) -> str:
    return text.replace(" ", "").replace("।", "").replace("॥", "")


def check_verse(v: dict) -> None:
    missing = [k for k in NEED if not v.get(k)]
    if missing:
        raise ValueError(f"{v.get('id')}: missing {missing}")
    if not re.fullmatch(r"[a-z0-9_]+", v["id"]):
        raise ValueError(f"{v['id']}: id must use lowercase letters, digits and underscore only")
    if _plain(" ".join(v["lines"])) != _plain(v["sanskrit"]):
        raise ValueError(f"{v['id']}: lines do not add up to the full verse")
    if len(v["lines"]) < 2 or len(v["lines"]) != len(v["meaning_lines"]):
        raise ValueError(f"{v['id']}: need 2+ lines and one Nepali meaning per line")


def _find_chant(folder: Path, mantra_id: str) -> Path:
    for ext in AUDIO:
        p = folder / f"{mantra_id}{ext}"
        if p.is_file():
            return p
    raise FileNotFoundError(f"{mantra_id}: no chant recording in {folder}")


def _check_scene(path: Path) -> None:
    with Image.open(path) as pic:
        w, h = pic.size
        if w < 1404 or h < 2496:
            raise ValueError(f"{path.name}: too small ({w}x{h}); need at least 1404x2496")
        sat = ImageStat.Stat(pic.convert("RGB").convert("HSV").resize((90, 160))).mean[1]
        if sat < 24:
            raise ValueError(f"{path.name}: looks black-and-white")


def propose_cues(path: Path, lines: list[str]):
    """Suggest phrase times from silences. A person must still check them."""
    total = audio_duration(path)
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
         "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    sound, cursor = [], 0.0
    for i, s in enumerate(starts):
        s = max(s, 0.0)
        if s - cursor >= 0.4:
            sound.append((cursor, s))
        cursor = ends[i] if i < len(ends) else total
    if cursor < total - 0.4:
        sound.append((cursor, total))
    if len(sound) != len(lines):
        return None
    return [{"text": t, "start_seconds": round(a, 2), "end_seconds": round(min(b, total), 2)}
            for t, (a, b) in zip(lines, sound)]


def _same_passage(existing: dict, incoming: dict) -> bool:
    return (existing["source"] == incoming["source"]
            and existing["reference"] == incoming["reference"]
            and fingerprint(existing["sanskrit"]) == fingerprint(incoming["sanskrit"]))


def prepare(root: Path = ROOT, speak=None, clean: bool = False,
            catalog_ids: list[str] | None = None) -> list[str]:
    inc = root / "incoming"
    if catalog_ids:
        inventory = load_catalog(root)
        unknown = set(catalog_ids) - inventory.keys()
        if unknown:
            raise ValueError(f"Unknown scripture catalog IDs: {sorted(unknown)}")
        verses = [inventory[mid] for mid in dict.fromkeys(catalog_ids)]
    else:
        verses = json.loads((inc / "verses.json").read_text(encoding="utf-8"))
        inventory = load_catalog(root) if (root / CATALOG).is_file() else {}
    catalog = load_verified(root / "data" / "verified_mantras.json")
    known = {item["id"]: item for item in catalog}
    known_text = {fingerprint(item["sanskrit"]): item["id"] for item in catalog}
    done = []
    for v in verses:
        mid = v.get("id")
        source_entry = inventory.get(mid)
        if source_entry:
            require_morning_entry(source_entry)
        check_verse(v)
        if source_entry:
            if (not _same_passage(source_entry, v) or v["lines"] != source_entry["lines"]
                    or v["meaning_lines"] != source_entry["meaning_lines"]):
                raise ValueError(f"{mid}: input differs from the verified catalog")
            v = source_entry
        existing = known.get(mid)
        if existing and not _same_passage(existing, v):
            raise ValueError(f"{mid}: cannot change existing scripture identity")
        if known_text.get(fingerprint(v["sanskrit"]), mid) != mid:
            raise ValueError(f"{mid}: scripture already exists under another id")
        if (existing and all(existing.get(field) for field in PRODUCTION_FIELDS)) or (
            root / "data" / "candidates" / f"{mid}.json"
        ).is_file():
            print(f"{mid}: already prepared, skipped")
            continue
        chant_src = _find_chant(inc / "chants", mid)
        scene_src = sorted(p for p in (inc / "scenes" / mid).glob("*") if p.suffix.lower() in IMAGES)
        if len(scene_src) != len(v["lines"]):
            raise ValueError(f"{mid}: need exactly {len(v['lines'])} scene images, found {len(scene_src)}")
        used = {}
        for p in (root / "assets" / "scenes").rglob("*"):
            if p.is_file() and p.parent.name != mid:
                used[sha256_file(p)] = p
        seen = set()
        for p in scene_src:
            _check_scene(p)
            digest = sha256_file(p)
            if digest in seen or digest in used:
                raise ValueError(f"{mid}: image {p.name} was already used; every image must be new")
            seen.add(digest)
        local_narration = [inc / "narration" / mid / f"{n}.mp3"
                           for n in range(1, len(v["meaning_lines"]) + 1)]
        if source_entry and any(not path.is_file() or path.stat().st_size < 4096
                                or audio_duration(path) < .5 for path in local_narration):
            raise ValueError(f"{mid}: supply reviewed Nepali MP3s in incoming/narration/{mid}/")
        chant_dest = root / "assets" / "chanting" / f"{mid}{chant_src.suffix.lower()}"
        chant_dest.parent.mkdir(parents=True, exist_ok=True)
        chant_dest.write_bytes(chant_src.read_bytes())
        scenes = []
        for n, p in enumerate(scene_src, 1):
            d = root / "assets" / "scenes" / mid / f"scene_{n}{p.suffix.lower()}"
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes(p.read_bytes())
            scenes.append(d.relative_to(root).as_posix())
        narration = []
        for n, line in enumerate(v["meaning_lines"], 1):
            d = root / "assets" / "narration" / f"{mid}_{n}.mp3"
            d.parent.mkdir(parents=True, exist_ok=True)
            if source_entry:
                d.write_bytes(local_narration[n - 1].read_bytes())
            elif not d.is_file():
                if speak is None:
                    from .voice import speak_nepali as speak
                speak(line, d)
            narration.append(d.relative_to(root).as_posix())
        review = root / "data" / "chant_reviews" / f"{mid}.json"
        review.parent.mkdir(parents=True, exist_ok=True)
        if not review.is_file():
            cues = propose_cues(chant_dest, v["lines"]) or [
                {"text": t, "start_seconds": None, "end_seconds": None} for t in v["lines"]]
            review.write_text(json.dumps({
                "mantra_id": mid, "audio_kind": "human_original",
                "is_human_recitation": False, "recording_listened_to": False,
                "words_checked_by_human": False, "pronunciation_checked_by_human": False,
                "usage_rights_checked": False, "no_time_stretch": True, "speed_factor": 1,
                "sha256": sha256_file(chant_dest), "reviewer": "", "reviewed_at": "",
                "license_evidence": "", "release_approved_by": "", "release_approved_at": "",
                "cues": cues}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cand = root / "data" / "candidates" / f"{mid}.json"
        metadata = {key: v[key] for key in (CATALOG_FIELDS if source_entry else NEED)}
        metadata["nepali_explanation"] = v.get("nepali_explanation") or " ".join(v["meaning_lines"])
        persist_json({
            **metadata,
            "verification_status": "pending",
            "chant_file": chant_dest.relative_to(root).as_posix(),
            "chant_review_file": review.relative_to(root).as_posix(),
            "scene_images": scenes,
            "narration_files": narration,
        }, cand)
        if clean:
            chant_src.unlink()
            for p in scene_src:
                p.unlink()
        done.append(mid)
    return done


def promote(mantra_id: str, text_verified: bool, root: Path = ROOT) -> None:
    if not text_verified:
        raise PermissionError("Check the verse text against its source, then pass --text-verified")
    if not re.fullmatch(r"[a-z0-9_]+", mantra_id):
        raise ValueError("Invalid mantra id")
    from .auto_renderer import approved_catalog_item
    cand = root / "data" / "candidates" / f"{mantra_id}.json"
    item = json.loads(cand.read_text(encoding="utf-8"))
    if item["id"] != mantra_id:
        raise ValueError("Candidate ID does not match the requested ID")
    source_entry = load_catalog(root).get(mantra_id) if (root / CATALOG).is_file() else None
    if source_entry:
        require_morning_entry(source_entry)
        if any(item.get(field) != source_entry[field] for field in CATALOG_FIELDS):
            raise ValueError(f"{mantra_id}: staged candidate differs from approved scripture inventory")
        for field in ("doctrinal_review", "doctrinal_reviewer", "doctrinal_reviewed_at"):
            if field in source_entry:
                item[field] = source_entry[field]
    item["verification_status"] = "verified"
    approved_catalog_item(item, root)
    cat = root / "data" / "verified_mantras.json"
    items = load_verified(cat)
    fp = fingerprint(item["sanskrit"])
    for index, existing in enumerate(items):
        if existing["id"] == mantra_id:
            if not _same_passage(existing, item):
                raise ValueError(f"{mantra_id}: cannot change existing scripture identity")
            if all(existing.get(field) for field in PRODUCTION_FIELDS):
                raise ValueError(f"{mantra_id}: production catalog entry already exists")
            enriched = {**existing, **item}
            if not enriched.get("music_license_file"):
                enriched.pop("music_file", None)
            items[index] = enriched
            break
        if fingerprint(existing["sanskrit"]) == fp:
            raise ValueError(f"{mantra_id}: scripture already exists under another id")
    else:
        items.append(item)
    persist_json(items, cat)
    cand.unlink()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--clean", action="store_true", help="delete the incoming copies after they are stored")
    prep.add_argument("--catalog-id", action="append", help="Select a verified inventory entry")
    pr = sub.add_parser("promote")
    pr.add_argument("mantra_id")
    pr.add_argument("--text-verified", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "prepare":
        for mid in prepare(clean=args.clean, catalog_ids=args.catalog_id):
            print(f"{mid}: prepared. Next: listen to the chant, fix the cue times and set the "
                  f"checks to true in data/chant_reviews/{mid}.json, then run promote.")
    else:
        promote(args.mantra_id, args.text_verified)
        print(f"{args.mantra_id}: saved to the verified catalog.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
