"""Generic original-asset Sanskrit→Nepali production renderer.

No fabricated scripture, no slowed TTS Sanskrit, no reused image files.
Each catalog item requires human-reviewed chant, approved narration, and
different original color scene files. Reuses V4 frame engine.
"""
from __future__ import annotations

import json
from pathlib import Path

from .chant_gate import approve_recording, ChantRejected, audio_duration
from .dual_automation import validate_assets, PublicationBlocked
from PIL import Image, ImageStat
from .quality import check_video

ROOT = Path(__file__).resolve().parents[1]
NEEDED = (
    "id", "title", "source", "reference", "sanskrit", "scripture_evidence",
    "verification_status", "lines", "meaning_lines", "chant_file",
    "chant_review_file", "scene_images", "narration_files",
)

def normalize_catalog_item(item: dict) -> dict:
    missing = [field for field in NEEDED if not item.get(field)]
    if missing:
        raise ValueError(f"Catalog record {item.get('id')} missing required fields: {missing}")
    if item["verification_status"] != "verified":
        raise ValueError("Scripture requires independent verification")
    if len(item["lines"]) != len(item["meaning_lines"]):
        raise ValueError("Every Sanskrit phrase requires its matching Nepali explanation")
    if len(item["scene_images"]) != len(item["lines"]):
        raise ValueError("Every mantra line must have its own original color image")
    if len(item["narration_files"]) != len(item["meaning_lines"]):
        raise ValueError("Every Nepali explanation requires complete approved narration")
    if len(item["scene_images"]) < 2:
        raise ValueError("At least two visually different scenes required")
    joined = " ".join(item["lines"]).replace(" ","").replace("।","").replace("॥","")
    verse = item["sanskrit"].replace(" ","").replace("।","").replace("॥","")
    if joined != verse:
        raise ValueError("The on-screen Sanskrit lines do not match the verified verse")
    return dict(item)

def approved_catalog_item(item: dict, root: Path = ROOT) -> dict:
    item = normalize_catalog_item(item)
    img_hashes = validate_assets(item, root)
    # Validate color/resolution BEFORE reserving a never-reused mantra.
    for scene_file in item["scene_images"]:
        image = root / scene_file
        try:
            with Image.open(image) as picture:
                w, h = picture.size
                if w < 1404 or h < 2496:
                    raise PublicationBlocked(f"Original scene too small for 1080x1920: {scene_file}")
                reduced = picture.convert("HSV").resize((90, 160))
                saturation = ImageStat.Stat(reduced).mean[1]
                if saturation < 24:
                    raise PublicationBlocked(f"Rejected black-and-white scene: {scene_file}")
        except (OSError, ValueError) as exc:
            raise PublicationBlocked(f"Unreadable or invalid scene: {scene_file}") from exc
    scripture = {
        "id": item["id"], "title": item["title"], "reference": f'{item["source"]} {item["reference"]}',
        "lines": item["lines"], "meaning_lines": item["meaning_lines"]
    }
    chant = root / item["chant_file"]
    review = root / item["chant_review_file"]
    checked = approve_recording(chant, review, scripture)
    if checked["duration"] < 1:
        raise ChantRejected("Human mantra chant is too short")
    for name in item["narration_files"]:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise PublicationBlocked("Unsafe narrator path")
        file = root / relative
        if not file.is_file() or file.stat().st_size < 4096:
            raise PublicationBlocked(f"Approved, intelligible Nepali narration missing: {name}")
        if audio_duration(file) < .5:
            raise PublicationBlocked("Narration is suspiciously short")
    return {"mantra": item, "scripture": scripture,
            "chant_review": checked, "scene_hashes": img_hashes}

def render_item(item: dict, output: Path, root: Path = ROOT) -> dict:
    """Production-video gate, no upload, and no new TTS provider expenses."""
    from .production_style import reject_legacy
    reject_legacy("legacy image-based production")
    from . import maha_v4_video as engine
    approved = approved_catalog_item(item, root)
    normalized = approved["mantra"]
    scripture = approved["scripture"]
    chant = approved["chant_review"]
    font = engine.find_font()
    boards = [{"line_index": idx, "kind": "sanskrit", "image": p}
              for idx, p in enumerate(normalized["scene_images"])]
    images = engine.verify_scenes(scripture, {"scenes": boards}, font)
    import tempfile
    with tempfile.TemporaryDirectory(prefix="dual_mantra_") as tmp:
        workspace = Path(tmp)
        narration = [root / name for name in normalized["narration_files"]]
        durations = [audio_duration(p) for p in narration]
        cues, _ = engine.narration_timeline(
            chant["cues"], chant["duration"], scripture["meaning_lines"], durations, gap=.4
        )
        combined = workspace / "narration.wav"
        engine.concat_audio(chant["path"], narration, combined, gap=.4)
        mixed = workspace / "mastered.wav"
        music = normalized.get("music_file")
        bed = root / music if music else None
        if music:
            meta = normalized.get("music_license_file")
            if not meta or not (root / meta).is_file():
                raise PublicationBlocked("Music license approval missing")
        engine.normalized_audio(combined, mixed, music_path=bed)
        result = engine.render_mp4(images, cues, mixed, scripture, font, Path(output))
        technical = check_video(Path(output))
        if abs(result["seconds"] - technical["duration_seconds"]) > .1:
            raise PublicationBlocked("Truncated or desynchronized vertical MP4")
        result.update({
            "quality": technical, "mantra_id": normalized["id"],
            "scene_source_hashes": approved["scene_hashes"],
            "human_chant_sha256": chant["sha256"],
            "scripture_reference": scripture["reference"],
            "youtube_uploaded": False, "tiktok_uploaded": False
        })
        Path(output).with_suffix(".json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return result
