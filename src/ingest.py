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
from .mantra_registry import fingerprint

AUDIO = (".ogg", ".mp3", ".wav", ".m4a", ".flac")
IMAGES = (".jpg", ".jpeg", ".png")
NEED = ("id", "title", "source", "reference", "sanskrit", "lines", "meaning_lines", "scripture_evidence")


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


def prepare(root: Path = ROOT, speak=None, clean: bool = False) -> list[str]:
    if speak is None:
        from .voice import speak_nepali as speak
    inc = root / "incoming"
    verses = json.loads((inc / "verses.json").read_text(encoding="utf-8"))
    catalog = json.loads((root / "data" / "verified_mantras.json").read_text(encoding="utf-8"))
    known = {i["id"] for i in catalog}
    done = []
    for v in verses:
        check_verse(v)
        mid = v["id"]
        if mid in known or (root / "data" / "candidates" / f"{mid}.json").is_file():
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
            if not d.is_file():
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
        cand.parent.mkdir(parents=True, exist_ok=True)
        cand.write_text(json.dumps({
            "id": mid, "title": v["title"], "source": v["source"], "reference": v["reference"],
            "sanskrit": v["sanskrit"], "lines": v["lines"], "meaning_lines": v["meaning_lines"],
            "nepali_explanation": " ".join(v["meaning_lines"]),
            "verification_status": "pending", "scripture_evidence": v["scripture_evidence"],
            "chant_file": chant_dest.relative_to(root).as_posix(),
            "chant_review_file": review.relative_to(root).as_posix(),
            "scene_images": scenes, "narration_files": narration},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if clean:
            chant_src.unlink()
            for p in scene_src:
                p.unlink()
        done.append(mid)
    return done


def promote(mantra_id: str, text_verified: bool, root: Path = ROOT) -> None:
    if not text_verified:
        raise PermissionError("Check the verse text against its source, then pass --text-verified")
    from .auto_renderer import approved_catalog_item
    cand = root / "data" / "candidates" / f"{mantra_id}.json"
    item = json.loads(cand.read_text(encoding="utf-8"))
    item["verification_status"] = "verified"
    approved_catalog_item(item, root)  # raises if review, cues, images or audio are not approved
    cat = root / "data" / "verified_mantras.json"
    items = json.loads(cat.read_text(encoding="utf-8"))
    fp = fingerprint(item["sanskrit"])
    if any(i["id"] == item["id"] or fingerprint(i["sanskrit"]) == fp for i in items):
        raise ValueError(f"{mantra_id} is already in the catalog")
    items.append(item)
    cat.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cand.unlink()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--clean", action="store_true", help="delete the incoming copies after they are stored")
    pr = sub.add_parser("promote")
    pr.add_argument("mantra_id")
    pr.add_argument("--text-verified", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "prepare":
        for mid in prepare(clean=args.clean):
            print(f"{mid}: prepared. Next: listen to the chant, fix the cue times and set the "
                  f"checks to true in data/chant_reviews/{mid}.json, then run promote.")
    else:
        promote(args.mantra_id, args.text_verified)
        print(f"{args.mantra_id}: added to the verified catalog.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
