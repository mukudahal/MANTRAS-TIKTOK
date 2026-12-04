"""Held, source-bound visual handoff for both daily content types.

No network, generation, renderer or publishing API is invoked here. A plan
passing these checks is NOT proof of visual or linguistic correctness.
"""
from hashlib import sha256
import json
import re
import unicodedata

CAPS = {"morning": 120, "evening": 300}
STYLE = "cinematic_3d_v1"


def fingerprint(value):
    normalized = unicodedata.normalize("NFC", value).casefold()
    normalized = "".join(c for c in normalized if c.isalnum() or unicodedata.category(c).startswith("M"))
    if not normalized:
        raise ValueError("Empty content")
    return sha256(normalized.encode("utf-8")).hexdigest()


def visual_handoff(slot, segments, history=()):
    """Bind exact narration and cited scene context to new animation requests.

    Each segment is supplied by a source-aware planner, not a deity-specific
    template. Times include introductions, chanting, dialogue and endings.
    Rendered output still requires independent semantic and audiovisual QA.
    """
    if slot not in CAPS or not isinstance(segments, list) or not segments:
        raise ValueError("Invalid slot or empty timeline")
    prior = {item["visual_fingerprint"] for item in history}
    seen, elapsed, result = set(), 0, []
    for seg in segments:
        required = {"start_seconds", "end_seconds", "narration", "language",
                    "source_reference", "setting", "characters", "action",
                    "camera", "lighting", "motion"}
        if not isinstance(seg, dict) or not required <= seg.keys():
            raise ValueError("Missing source-bound scene metadata")
        start, end = seg["start_seconds"], seg["end_seconds"]
        if type(start) is not int or type(end) is not int or start != elapsed or not start < end <= CAPS[slot]:
            raise ValueError("Noncontiguous scene or duration cap exceeded")
        allowed = {"ne-NP"} if slot == "evening" else {"ne-NP", "sa"}
        if seg["language"] not in allowed:
            raise ValueError("Wrong narration language for slot")
        for field in ("narration", "source_reference", "setting", "action", "camera", "lighting", "motion"):
            if not isinstance(seg[field], str) or not seg[field].strip():
                raise ValueError(f"Missing {field}")
        if not re.search(r"[\u0904-\u0939]", seg["narration"]) or any(
                c.isalpha() and not "\u0900" <= c <= "\u097f" for c in seg["narration"]):
            raise ValueError("Spoken content must use Devanagari")
        chars = seg["characters"]
        if not isinstance(chars, list) or any(not isinstance(c, str) or not c.strip() for c in chars):
            raise ValueError("Invalid characters")
        visual = {k: seg[k] for k in ("setting", "characters", "action", "camera", "lighting", "motion")}
        key = fingerprint(json.dumps(visual, ensure_ascii=False, sort_keys=True))
        if key in seen or key in prior:
            raise ValueError("Repeated visual direction")
        seen.add(key)
        result.append({**seg, "visual_fingerprint": key,
                       "narration_fingerprint": fingerprint(seg["narration"]),
                       "style_lock": STYLE, "width": 1080, "height": 1920, "fps": 30,
                       "requires_independent_visual_match_qa": True})
        elapsed = end
    return {"slot": slot, "duration_seconds": elapsed, "scenes": result, "release_ready": False}


def next_episode(series, completed):
    """Select the next unconsumed episode without a fixed series length.

    The caller supplies a validated, complete, immutable series plan and
    durable confirmed episode IDs. A gap is an error, never a reason to skip.
    """
    episodes = series["episodes"]
    if not episodes:
        raise ValueError("Empty series")
    ids = [x["id"] for x in episodes]
    if len(set(ids)) != len(ids) or [x["part"] for x in episodes] != list(range(1, len(ids) + 1)):
        raise ValueError("Invalid episode order")
    done = set(completed)
    used = [i for i in ids if i in done]
    if used != ids[:len(used)]:
        raise ValueError("Noncontiguous completed series")
    return episodes[len(used)] if len(used) < len(ids) else None
