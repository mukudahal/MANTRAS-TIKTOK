"""Do not treat arbitrary Sanskrit TTS or an unreviewed recital as sacred chanting.

Only a reviewer-approved human recitation of the matching mantra is allowed.
Timings must be aligned to the SAME audio source hash; never stretch it.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any


class ChantRejected(ValueError):
    """Preview publishing must stop on unverified chanting."""


def sha256_file(path: Path) -> str:
    sha = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def audio_duration(path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_type:format=duration",
        "-of", "json", str(path),
    ]
    try:
        raw = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=45)
        report = json.loads(raw)
        if not report.get("streams") or report["streams"][0].get("codec_type") != "audio":
            raise ChantRejected("Source has no audio stream")
        duration = float(report["format"]["duration"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        raise ChantRejected(f"ffprobe could not verify the chant: {exc}") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise ChantRejected("Chant has invalid duration")
    return duration


def validate_cues(
    cues: list[dict[str, Any]], lines: list[str], duration_seconds: float
) -> list[dict[str, Any]]:
    """Validate exact manual/aligned cues; do not divide a recording by guesses."""
    if not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise ChantRejected("Chant has invalid duration")
    if len(cues) != len(lines) or not lines:
        raise ChantRejected("Exactly one verified cue per original Sanskrit phrase is required")
    last_end = 0.0
    clean: list[dict[str, Any]] = []
    for index, (cue, expected) in enumerate(zip(cues, lines)):
        if not isinstance(cue, dict) or cue.get("text") != expected:
            raise ChantRejected(f"Cue {index + 1} Sanskrit text differs from the scripture")
        try:
            raw_start, raw_end = cue["start_seconds"], cue["end_seconds"]
            if isinstance(raw_start, bool) or isinstance(raw_end, bool):
                raise TypeError("Boolean times are invalid")
            start, end = float(raw_start), float(raw_end)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            raise ChantRejected(f"Cue {index + 1} needs finite numeric times") from exc
        if not math.isfinite(start) or not math.isfinite(end):
            raise ChantRejected(f"Cue {index + 1} needs finite numeric times")
        if start < 0 or end - start < 0.4 or end > duration_seconds + 0.08:
            raise ChantRejected(f"Cue {index + 1} timing is outside the actual recording")
        if start < last_end - 0.025:
            raise ChantRejected(f"Cue {index + 1} overlaps a prior Sanskrit phrase")
        if index == 0 and start > 2.0:
            raise ChantRejected("First mantra phrase starts too late; check the audio")
        last_end = end
        clean.append({"text": expected, "start_seconds": start, "end_seconds": end})
    if duration_seconds - last_end > 3.0:
        raise ChantRejected("Final Sanskrit cue omits too much of the source audio")
    return clean


def approve_recording(
    chant_path: Path, review_path: Path, scripture: dict[str, Any]
) -> dict[str, Any]:
    """Fail closed until a human reviewer approves sound, words, and usage rights."""
    chant_path = Path(chant_path)
    if not chant_path.is_file() or chant_path.stat().st_size < 4096:
        raise ChantRejected(f"Human recitation missing: {chant_path}")
    review_path = Path(review_path)
    if not review_path.is_file():
        raise ChantRejected(f"Signed-off audio review missing: {review_path}")
    try:
        review = json.loads(review_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ChantRejected("Could not read the audio review JSON") from exc
    if not isinstance(review, dict):
        raise ChantRejected("Audio review must be a JSON object")
    required_true = (
        "is_human_recitation", "words_checked_by_human",
        "pronunciation_checked_by_human", "usage_rights_checked",
        "no_time_stretch", "recording_listened_to",
    )
    if any(review.get(k) is not True for k in required_true):
        raise ChantRejected("Human pronunciation, authenticity and rights review not approved")
    evidence = ("reviewer", "reviewed_at", "license_evidence")
    if any(not isinstance(review.get(key), str) or not review[key].strip() for key in evidence):
        raise ChantRejected("Reviewer name, date and rights evidence are mandatory")
    if review.get("mantra_id") != scripture["id"]:
        raise ChantRejected("Recording approved for the wrong mantra")
    digest = sha256_file(chant_path)
    if review.get("sha256") != digest:
        raise ChantRejected("Chant file has changed since the pronunciation review")
    duration = audio_duration(chant_path)
    speed = review.get("speed_factor", 1.0)
    if review.get("audio_kind") != "human_original" or isinstance(speed, bool) or speed != 1.0:
        raise ChantRejected("AI-voice chanting and altered-speed recordings are prohibited")
    cue_rows = review.get("cues")
    if not isinstance(cue_rows, list):
        raise ChantRejected("Missing individually synchronized Sanskrit phrase cues")
    cues = validate_cues(cue_rows, scripture["lines"], duration)
    return {"path": chant_path, "sha256": digest, "duration": duration,
            "cues": cues, "reviewer": review["reviewer"],
            "license_evidence": review["license_evidence"]}


def ready_for_release(review: dict[str, Any]) -> bool:
    return bool(review.get("release_approved_by") and review.get("release_approved_at"))
