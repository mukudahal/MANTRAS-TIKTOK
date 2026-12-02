"""Compile a cited Nepali retelling from curated beats and a shot plan."""

import argparse
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

from .chant_gate import audio_duration
from .config import ROOT

MIN_SECONDS = 60
MAX_SECONDS = 180
WORDS_PER_MINUTE = 120


def _fields(obj, required, label):
    if not isinstance(obj, dict) or obj.keys() != set(required):
        raise ValueError(f"{label}: expected {', '.join(required)}")


def _prose(value, label, *, nepali=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: text required")
    if nepali and not re.search(r"[\u0904-\u0939]", value):
        raise ValueError(f"{label}: Nepali narration required")
    return value.strip()


def _seconds(value, label):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{label}: positive whole seconds required")
    return value


def _records(values, label):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{label}: at least one record required")
    return values


def _index(values, label):
    index = {}
    for record in _records(values, label):
        ident = record.get("id") if isinstance(record, dict) else None
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9_]+", ident) or ident in index:
            raise ValueError(f"{label}: invalid or repeated ID {ident!r}")
        index[ident] = record
    return index


def compile_story(story, plan):
    """Accept narration only from consecutively used, cited editorial beats."""
    _fields(story, ("id", "title", "kind", "sources", "beats"), "story")
    _fields(plan, ("story_id", "episodes"), "plan")
    if story["kind"] != "original_retelling" or story["id"] != plan["story_id"]:
        raise ValueError("Plan must name a source-backed original retelling")
    story_id = story["id"]
    if not isinstance(story_id, str) or not re.fullmatch(r"[a-z0-9_]+", story_id):
        raise ValueError("Invalid story ID")
    title = _prose(story["title"], "story title", nepali=True)
    sources = _index(story["sources"], "sources")
    for source in sources.values():
        _fields(source, ("id", "work", "edition", "url", "license"), "source")
        url = urlsplit(_prose(source["url"], "source URL"))
        if url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("Source must have a public HTTPS citation")
        for field in ("work", "edition", "license"):
            _prose(source[field], field)

    beats = _index(story["beats"], "beats")
    for beat in beats.values():
        _fields(beat, ("id", "source_id", "reference", "summary", "narration"), "beat")
        if not isinstance(beat["source_id"], str) or beat["source_id"] not in sources:
            raise ValueError(f"{beat['id']}: missing cited source")
        _prose(beat["reference"], "verse reference")
        for field in ("summary", "narration"):
            _prose(beat[field], field, nepali=True)

    expected = iter(beats)
    previous = None
    episodes = []
    for number, spec in enumerate(_records(plan["episodes"], "episodes"), 1):
        _fields(spec, ("title", "recap_seconds", "scenes"), "episode")
        episode_title = _prose(spec["title"], "episode title", nepali=True)
        recap_seconds = spec["recap_seconds"]
        if type(recap_seconds) is not int or (previous is None and recap_seconds != 0) or (
            previous is not None and not 5 <= recap_seconds <= 15
        ):
            raise ValueError("Use no recap for episode one and a 5–15 second recap thereafter")

        recap = f"अघिल्लो भागमा {previous['outline']}" if previous else ""
        recap_scene = None
        if previous:
            recap_scene = {
                "beat_id": previous["beat_id"],
                "start_seconds": 0,
                "end_seconds": recap_seconds,
                "citation": previous["citation"],
                "narration_nepali": recap,
                "shots": [{**previous["shots"][-1], "start_seconds": 0, "end_seconds": recap_seconds}],
            }
        if recap and _speech_seconds(recap) > recap_seconds:
            raise ValueError("Previous episode recap does not fit its slot")
        narration = [recap] if recap else []
        elapsed = recap_seconds
        scenes = []
        for scene in _records(spec["scenes"], "scenes"):
            _fields(scene, ("beat_id", "shots"), "scene")
            beat_id = scene["beat_id"]
            if not isinstance(beat_id, str) or beat_id != next(expected, None):
                raise ValueError(f"{beat_id!r}: beats must be cited, unique, and in source order")
            beat = beats[beat_id]
            shots = []
            start = elapsed
            for shot in _records(scene["shots"], "shots"):
                _fields(shot, ("seconds", "framing", "camera", "action", "sound"), "shot")
                end = elapsed + _seconds(shot["seconds"], "shot")
                if end > MAX_SECONDS:
                    raise ValueError(f"Episode {number} exceeds the {MAX_SECONDS}s hard cap")
                shots.append({
                    "start_seconds": elapsed,
                    "end_seconds": end,
                    **{key: _prose(shot[key], key) for key in ("framing", "camera", "action", "sound")},
                })
                elapsed = end
            if _speech_seconds(beat["narration"]) > elapsed - start:
                raise ValueError(f"{beat_id}: narration exceeds the scene timing budget")
            narration.append(beat["narration"])
            scenes.append({
                "beat_id": beat_id,
                "start_seconds": start,
                "end_seconds": elapsed,
                "outline": beat["summary"],
                "citation": {**sources[beat["source_id"]], "reference": beat["reference"]},
                "narration_nepali": beat["narration"],
                "shots": shots,
            })
        if elapsed < MIN_SECONDS:
            raise ValueError(f"Episode {number} must be at least {MIN_SECONDS}s")
        previous = scenes[-1]
        episodes.append({
            "id": f"{story_id}_ep{number:02d}",
            "part": number,
            "title": episode_title,
            "planned_seconds": elapsed,
            "recap_seconds": recap_seconds,
            "recap_nepali": recap,
            "recap_scene": recap_scene,
            "payoff_nepali": previous["outline"],
            "narration_nepali": "\n\n".join(narration),
            "scenes": scenes,
        })
    if next(expected, None) is not None:
        raise ValueError("The episode plan omits source beats")
    return {
        "version": 1, "story_id": story_id, "title": title,
        "kind": "original_retelling", "disclosure_nepali": "मूल स्रोतमा आधारित मौलिक पुनर्कथन",
        "words_per_minute_estimate": WORDS_PER_MINUTE,
        "episodes": episodes,
    }


def _speech_seconds(text):
    return math.ceil(len(text.split()) * 60 / WORDS_PER_MINUTE)


def verify_narration(path, planned_seconds):
    """Check measured narration using the existing FFprobe audio-stream probe."""
    seconds = audio_duration(path)
    if not math.isfinite(seconds) or not 0 < seconds <= min(planned_seconds, MAX_SECONDS):
        raise ValueError("Measured narration exceeds the episode budget or is invalid")
    return seconds


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story_id")
    parser.add_argument("--episode", type=int, help="Emit one episode by its one-based part number")
    parser.add_argument("--narration", type=Path, help="Check optional measured audio for the selected episode")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9_]+", args.story_id):
        parser.error("invalid story id")
    if args.narration and args.episode is None:
        parser.error("--narration requires --episode")
    story, plan = (json.loads((ROOT / "data" / folder / f"{args.story_id}.json").read_text(encoding="utf-8"))
                   for folder in ("stories", "story_plans"))
    if story.get("id") != args.story_id:
        parser.error("story file does not match the requested ID")
    result = compile_story(story, plan)
    if args.episode is not None:
        if not 1 <= args.episode <= len(result["episodes"]):
            parser.error("episode number out of range")
        result["episodes"] = [result["episodes"][args.episode - 1]]
        if args.narration:
            episode = result["episodes"][0]
            episode["measured_narration_seconds"] = verify_narration(args.narration, episode["planned_seconds"])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
