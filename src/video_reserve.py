"""Private, atomic storage and inventory for already reviewed production MP4s.

No rendering, automatic quality approval, network or publication. Run on a
durable private Linux filesystem, not a public GitHub runner's scratch disk.
Only a trusted review process may issue the approval receipt.
"""
from __future__ import annotations

from contextlib import contextmanager
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata
import fcntl

from .cinematic_assembly import probe
from .buffer_direct_upload_plan import MAX_SINGLE_UPLOAD

ROOT = Path(__file__).resolve().parents[1]
TARGET_PER_SLOT = 2
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,95}")
DIGEST = re.compile(r"[a-f0-9]{64}")
REVIEW_FIELDS = ("release_approved", "burned_in_text_reviewed",
                 "actual_character_motion_reviewed", "scripture_and_voice_reviewed",
                 "usage_rights_reviewed")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def private_root(root):
    root = Path(root)
    if root.is_symlink():
        raise ValueError("Reserve root may not be a symlink")
    root = root.resolve()
    if root == ROOT or ROOT in root.parents:
        raise ValueError("Reserve must be outside the public repository")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not root.is_dir() or root.stat().st_mode & 0o077:
        raise ValueError("Reserve root must be a private directory")
    return root


@contextmanager
def locked(root):
    fd = os.open(root / ".lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def editorial_identity(receipt, slot):
    """Identify reviewed content independently of filenames and MP4 encoding.

    The key is the canonical source/verse for chants or the stable plot ID
    for stories. Text is the reviewed core verse (without invocation) or the
    spoken story; normalized punctuation and spacing do not create novelty.
    These fields do not substitute for source and editorial review.
    """
    key, text = receipt.get("editorial_key"), receipt.get("canonical_text")
    prefix = "verse_" if slot == "morning" else "story_"
    if not isinstance(key, str) or not NAME.fullmatch(key) or not key.startswith(prefix) or len(key) == len(prefix):
        raise ValueError("Missing canonical verse or story identity")
    if not isinstance(text, str) or not 12 <= len(text) <= 4000:
        raise ValueError("Missing or oversized reviewed canonical text")
    raw = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(
        ch for ch in raw
        if unicodedata.category(ch)[0] in {"L", "M", "N"}
        and not 0x0951 <= ord(ch) <= 0x0954
    )
    if sum("\u0904" <= ch <= "\u0939" for ch in normalized) < 8:
        raise ValueError("Canonical text must retain Sanskrit or Nepali in Devanagari")
    return key, hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def verify_receipt(receipt):
    if not isinstance(receipt, dict):
        raise ValueError("Review receipt required")
    ident, slot, sha = (receipt.get(k) for k in ("content_id", "slot", "output_sha256"))
    if not isinstance(ident, str) or not NAME.fullmatch(ident):
        raise ValueError("Invalid unique content ID")
    if slot not in {"morning", "evening"}:
        raise ValueError("Unknown reserve slot")
    if not isinstance(sha, str) or not DIGEST.fullmatch(sha):
        raise ValueError("Missing approved output hash")
    if any(receipt.get(k) is not True for k in REVIEW_FIELDS):
        raise ValueError("Complete trusted review required; held candidate is not reserve-ready")
    if not isinstance(receipt.get("review_reference"), str) or not receipt["review_reference"].strip():
        raise ValueError("Missing review evidence reference")
    # A generic "scripture_and_voice_reviewed" flag cannot certify pronunciation.
    voice = receipt.get("voice_review")
    required_languages = {"nepali", "sanskrit"} if slot == "morning" else {"nepali"}
    if not isinstance(voice, dict) or set(voice) != required_languages:
        raise ValueError("Missing exact language-specific production voice evidence")
    for language, evidence in voice.items():
        if (not isinstance(evidence, dict)
                or evidence.get("source") not in {"owner_recording", "validated_owner_clone"}
                or evidence.get("pronunciation_validated") is not True
                or evidence.get("naturalness_validated") is not True
                or evidence.get("owner_identity_validated") is not True
                or evidence.get("usage_rights_validated") is not True
                or evidence.get("output_sha256") != sha
                or not isinstance(evidence.get("review_reference"), str)
                or not evidence["review_reference"].strip()):
            raise ValueError("Unvalidated or fallback narration: " + language)
    if (receipt.get("native_4k_render_reviewed") is not True
            or receipt.get("full_decode_passed") is not True):
        raise ValueError("Native 4K render and full decode review required")
    key, text_sha = editorial_identity(receipt, slot)
    return ident, slot, sha, key, text_sha


def verify_media(path, receipt, *, probe_media=probe):
    ident, slot, sha, key, text_sha = verify_receipt(receipt)
    path = Path(path)
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_SINGLE_UPLOAD:
        raise ValueError("Expected regular MP4 within current upload size limit; larger files require qualified resumable upload")
    if digest(path) != sha:
        raise ValueError("MP4 digest differs from reviewed file")
    data = probe_media(path)
    streams = data["streams"]
    video = [s for s in streams if s["codec_type"] == "video"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    lo, hi = (30, 60) if slot == "morning" else (60, 180)
    if len(streams) != 2 or len(video) != 1 or len(audio) != 1:
        raise ValueError("Expected exactly one video and one audio stream")
    v = video[0]
    if (v["codec_name"] != "h264" or audio[0]["codec_name"] != "aac"
            or (v["width"], v["height"]) != (2160, 3840)
            or any(Fraction(v.get(k, "0")) != 30 for k in ("avg_frame_rate", "r_frame_rate"))
            or not lo <= float(data["format"]["duration"]) <= hi):
        raise ValueError("MP4 failed locked production format")
    return {"content_id": ident, "slot": slot, "output_sha256": sha,
            "editorial_key": key, "canonical_text_sha256": text_sha,
            "bytes": path.stat().st_size}


def _inventory(root, *, probe_media=probe):
    result, identities = [], set()
    for folder in sorted(root.iterdir()):
        if folder.name.startswith("."):
            continue
        if folder.is_symlink() or not folder.is_dir() or folder.stat().st_mode & 0o077:
            raise ValueError("Unexpected or nonprivate reserve entry")
        receipt_path, media_path = folder / "review.json", folder / "video.mp4"
        for path in (receipt_path, media_path):
            if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
                raise ValueError("Missing or nonprivate reserve file")
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        row = verify_media(media_path, receipt, probe_media=probe_media)
        keys = {(k, row[k]) for k in ("output_sha256", "editorial_key", "canonical_text_sha256")}
        if row["content_id"] != folder.name or keys & identities:
            raise ValueError("Duplicate or mismatched reserve item")
        identities.update(keys)
        result.append(row)
    return result


def stage(root, video, receipt, *, probe_media=probe):
    """Save exact approved bytes and receipt atomically without overwriting."""
    root = private_root(root)
    row = verify_media(video, receipt, probe_media=probe_media)
    with locked(root):
        existing = _inventory(root, probe_media=probe_media)
        if any(x[k] == row[k] for x in existing for k in
               ("content_id", "output_sha256", "editorial_key", "canonical_text_sha256")):
            raise ValueError("Verse, story, or video already reserved")
        target = root / row["content_id"]
        if target.exists() or target.is_symlink():
            raise ValueError("Reserve destination already exists")
        tmp = Path(tempfile.mkdtemp(prefix=".stage-", dir=root))
        try:
            with Path(video).open("rb") as src, (tmp / "video.mp4").open("xb") as dst:
                os.fchmod(dst.fileno(), 0o600)
                shutil.copyfileobj(src, dst)
                dst.flush()
                os.fsync(dst.fileno())
            with (tmp / "review.json").open("x", encoding="utf-8") as dst:
                os.fchmod(dst.fileno(), 0o600)
                json.dump(receipt, dst)
                dst.flush()
                os.fsync(dst.fileno())
            verify_media(tmp / "video.mp4", receipt, probe_media=probe_media)
            if target.exists() or target.is_symlink():
                raise ValueError("Reserve destination already exists")
            tmp.rename(target)
            fd = os.open(root, os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
    return row


def plan(root, *, consumed_ids=(), consumed_hashes=(), probe_media=probe):
    """Exclude previously reserved/attempted/published content; never delete it."""
    root = private_root(root)
    ids, hashes = set(consumed_ids), set(consumed_hashes)
    with locked(root):
        rows = _inventory(root, probe_media=probe_media)
    ready = [x for x in rows if x["content_id"] not in ids and x["output_sha256"] not in hashes]
    counts = {s: sum(x["slot"] == s for x in ready) for s in ("morning", "evening")}
    needs = {s: max(0, TARGET_PER_SLOT - n) for s, n in counts.items()}
    return {"ready": counts, "ready_total": len(ready), "replenish": needs,
            "bootstrap_ready": not any(needs.values()), "ready_items": ready,
            "existing_approved_publications_should_continue": True}
