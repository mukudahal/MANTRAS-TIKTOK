"""Deterministic two-slot planning and fail-closed, cross-platform publication ledger.

No network calls here. A chant is used at most once across BOTH platforms, and
an image's exact bytes may never appear in more than one production video.
"""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
from .mantra_registry import fingerprint

SLOTS = {"0 7 * * *": "morning", "0 20 * * *": "evening"}
PLATFORMS = ("youtube", "tiktok")
FINAL_STATES = {"complete", "blocked", "uncertain"}


class PublicationBlocked(RuntimeError):
    pass


def slot_name(cron: str) -> str:
    if cron not in SLOTS:
        raise PublicationBlocked(f"Unknown US Eastern schedule {cron}; refusing to guess slot")
    return SLOTS[cron]


def select_unique_candidate(items: list[dict], history: list[dict]) -> dict:
    blocked_ids = {item.get("mantra_id") for item in history}
    blocked_hashes = {item.get("fingerprint") for item in history}
    for item in items:
        if item.get("verification_status") != "verified":
            continue
        if item["id"] not in blocked_ids and fingerprint(item["sanskrit"]) not in blocked_hashes:
            return item
    raise PublicationBlocked("No unused verified mantra. Do not repeat or fabricate a new verse.")


def validate_assets(item: dict, root: Path) -> list[str]:
    """Distinct original colored image files, one per phrase; SHA checks across posts."""
    paths = item.get("scene_images") or []
    if len(paths) < 2:
        raise PublicationBlocked("Each post requires at least two distinct real scene images")
    hashes = []
    for name in paths:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise PublicationBlocked("Scene image path escapes the repository")
        asset = root / path
        if not asset.is_file() or asset.stat().st_size < 1024:
            raise PublicationBlocked(f"Missing original colored scene image: {name}")
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
        if digest in hashes:
            raise PublicationBlocked("Same source image repeated within one video")
        hashes.append(digest)
    return hashes


def reserve_slot(
    records: list[dict], slot_key: str, mantra: dict, graphics_sha256: list[str],
    history: list[dict] | None = None,
) -> list[dict]:
    prior = list(history if history is not None else records)
    if any(x.get("slot_key") == slot_key for x in prior):
        raise PublicationBlocked(f"Already reserved/published slot {slot_key}")
    sha = fingerprint(mantra["sanskrit"])
    if any(x.get("mantra_id") == mantra["id"] or x.get("fingerprint") == sha for x in prior):
        raise PublicationBlocked("Mantra reused across a previous slot")
    if not graphics_sha256 or len(graphics_sha256) != len(set(graphics_sha256)):
        raise PublicationBlocked("Duplicate image fingerprints within a post")
    used = set()
    for entry in prior:
        used.update(entry.get("graphics_sha256", []))
    if used.intersection(graphics_sha256):
        raise PublicationBlocked("Image reused from a previously reserved/published post")
    result = list(records)
    result.append({
        "slot_key": slot_key,
        "mantra_id": mantra["id"], "fingerprint": sha,
        "graphics_sha256": list(graphics_sha256),
        "status": "reserved",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "platforms": {p: {"status": "not_started", "remote_id": None} for p in PLATFORMS},
    })
    return result


def update_platform(
    records: list[dict], slot_key: str, platform: str,
    status: str, remote_id: str | None = None,
) -> dict:
    if platform not in PLATFORMS:
        raise PublicationBlocked("Unrecognized platform")
    if status not in {"in_flight", "complete", "blocked", "uncertain"}:
        raise PublicationBlocked("Invalid platform state")
    matches = [x for x in records if x.get("slot_key") == slot_key]
    if len(matches) != 1:
        raise PublicationBlocked("Slot must exist exactly once")
    item = matches[0]
    state = item["platforms"][platform]
    if state["status"] != "not_started" and not (
        state["status"] == "in_flight" and status in {"complete", "uncertain", "blocked"}
    ):
        raise PublicationBlocked(f"Platform has been attempted: {platform} / {state['status']}")
    if status == "complete" and not remote_id:
        raise PublicationBlocked("Remote ID required to confirm publication")
    if remote_id:
        if state.get("remote_id") and state["remote_id"] != remote_id:
            raise PublicationBlocked("Remote publication ID cannot be replaced")
        state["remote_id"] = remote_id
    state["status"] = status
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    item["status"] = ("published" if all(
        p["status"] == "complete" for p in item["platforms"].values()
    ) else "platform_attempted")
    return item


def remember_remote_id(records: list[dict], slot_key: str, platform: str, remote_id: str) -> None:
    """Persist platform upload ID before sending content, enabling reconciliation."""
    if platform not in PLATFORMS or not remote_id:
        raise PublicationBlocked("Valid platform and remote ID are required")
    matches = [x for x in records if x.get("slot_key") == slot_key]
    if len(matches) != 1:
        raise PublicationBlocked("Cannot identify the upload reservation")
    p = matches[0]["platforms"][platform]
    if p["status"] != "in_flight" or p.get("remote_id"):
        raise PublicationBlocked("Cannot reinitialize or replace a remote publication ID")
    p["remote_id"] = remote_id
    p["updated_at"] = datetime.now(timezone.utc).isoformat()


def verify_release_settings(env: dict[str, str] | None = None) -> None:
    e = env if env is not None else os.environ
    if e.get("ENABLE_DUAL_PUBLICATION") != "true":
        raise PublicationBlocked("No dual-publication approval flag: safe preflight only")
    required = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN",
                "TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN",
                "TIKTOK_SECRET_ROTATOR_PAT", "TIKTOK_APP_AUDITED",
                "TIKTOK_CREATOR_CONSENT", "YOUTUBE_PUBLIC_APPROVED")
    missing = [name for name in required if not e.get(name)]
    if missing or e.get("TIKTOK_APP_AUDITED") != "true" or e.get("TIKTOK_CREATOR_CONSENT") != "true" or e.get("YOUTUBE_PUBLIC_APPROVED") != "true":
        raise PublicationBlocked("Cannot activate both public APIs: approved access/consent missing")


def persist_json(records: list[dict] | dict, path: Path) -> None:
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")
        temp = Path(f.name)
    temp.replace(path)


def persist_to_git(records: list[dict], path: Path, root: Path, message: str) -> None:
    """Upload attempts are FORBIDDEN unless this Git push finishes successfully."""
    import subprocess
    if os.getenv("GITHUB_ACTIONS") != "true":
        raise PublicationBlocked("Durable GitHub ledger only supported from Actions")
    persist_json(records, path)
    cmds = [
        ["git", "config", "user.name", "github-actions[bot]"],
        ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
        ["git", "add", str(path.relative_to(root))],
        ["git", "commit", "-m", message],
        ["git", "push", "origin", "HEAD:main"],
    ]
    for command in cmds:
        subprocess.run(command, cwd=root, check=True, capture_output=True, text=True)
