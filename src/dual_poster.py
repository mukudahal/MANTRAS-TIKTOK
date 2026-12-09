"""Two unique US Eastern-time publications/day to YouTube + TikTok, when authorized.

Crucial safety: commit a durable per-platform intent BEFORE ANY external
upload. If a remote response is ambiguous, never upload another copy.
No sample uploads, bypasses, or paid model APIs; halts when library is empty.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .auto_renderer import approved_catalog_item, render_item
from .dual_automation import (
    PublicationBlocked, persist_to_git, reserve_slot, select_unique_candidate,
    update_platform, remember_remote_id, verify_release_settings,
)
from .mantra_registry import load_verified, fingerprint
from .quality import check_video
from .config import ROOT

HISTORY = ROOT / "data" / "publication_history.json"
PLATFORM_URLS = {
    "youtube": "https://www.youtube.com/watch?v=",
}


def read_history() -> list[dict]:
    if not HISTORY.is_file():
        raise PublicationBlocked("No persistent publication ledger. Stop to avoid repeats.")
    data = json.loads(HISTORY.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise PublicationBlocked("Publication ledger is corrupted")
    return data


def slot_key(name: str) -> str:
    if name not in ("morning", "evening"):
        raise PublicationBlocked("Unknown schedule slot")
    dt = datetime.now(ZoneInfo("America/New_York"))
    return f"{dt.date().isoformat()}:{name}"


def ready_catalog(records: list[dict]) -> tuple[dict, dict]:
    all_items = load_verified()
    rejected = {}
    candidates = []
    for item in all_items:
        try:
            if item.get("id") in {r.get("mantra_id") for r in records}:
                continue
            if fingerprint(item["sanskrit"]) in {r.get("fingerprint") for r in records}:
                continue
            checked = approved_catalog_item(item, ROOT)
            used_graphics = {h for row in records for h in row.get("graphics_sha256", [])}
            if used_graphics.intersection(checked["scene_hashes"]):
                raise PublicationBlocked("A graphic was already used in a past publication")
            candidates.append((item, checked))
        except Exception as exc:
            # Describes unavailable inputs; never substitute invented scriptures or AI chanting.
            rejected[item.get("id", "<missing id>")] = str(exc)
    if not candidates:
        raise PublicationBlocked(
            f"No unused, fully reviewed content can be published. Issues: {rejected}"
        )
    selected = select_unique_candidate([p[0] for p in candidates], records)
    return next(p for p in candidates if p[0]["id"] == selected["id"])


def commit_history(history: list[dict], message: str) -> None:
    persist_to_git(history, HISTORY, ROOT, message)


def metadata(mantra: dict) -> tuple[str, str]:
    title = f'{mantra["title"]} | {mantra["source"]} {mantra["reference"]} | नेपाली अर्थ'
    title = title[:100]
    desc = (
        f'{mantra["sanskrit"]}\n\n'
        f'नेपाली अर्थ: {mantra["nepali_explanation"]}\n\n'
        f'मूल शास्त्र: {mantra["source"]} {mantra["reference"]}\n'
        f'शास्त्रीय स्रोत: {mantra["scripture_evidence"]}\n'
        'स्वतन्त्र रूपमा अधिकृत मानव मन्त्रोच्चारण र मौलिक दृश्यहरू।\n'
        '#Sanskrit #Mantra #Nepali #VedicWisdom'
    )
    return title, desc[:5000]


def ensure_tiktok_preflight(api, video_path: Path) -> None:
    from .chant_gate import audio_duration
    info = api.creator_info()
    if "PUBLIC_TO_EVERYONE" not in info.get("privacy_level_options", []):
        raise PublicationBlocked("TikTok creator cannot publish PUBLIC with this app")
    maximum = info.get("max_video_post_duration_sec")
    if not maximum or audio_duration(video_path) > float(maximum):
        raise PublicationBlocked("Whole mantra exceeds authorized TikTok duration; never truncate")


def execute_slot(name: str) -> dict:
    from .production_style import reject_legacy
    reject_legacy("legacy direct YouTube/TikTok production")
    verify_release_settings()
    records = read_history()
    key = slot_key(name)
    existing = [x for x in records if x.get("slot_key") == key]
    if existing:
        raise PublicationBlocked(
            f"Slot {key} already reserved/attempted. Prevent duplicate. Inspect ledger to reconcile."
        )
    mantra, ready = ready_catalog(records)
    graphics = ready["scene_hashes"]
    # Preflight all static requirements BEFORE reserving a unique mantra.
    from .youtube_api import YouTubePublisher
    from .tiktok_oauth import refresh_tiktok_access
    from .tiktok_api import TikTokPublisher
    # TikTok token rotates and persists securely; never print token or secrets.
    refreshed_access = refresh_tiktok_access()
    tiktok = TikTokPublisher(refreshed_access)
    youtube = YouTubePublisher()
    records = reserve_slot(records, key, mantra, graphics)
    commit_history(records, f"Reserve unique Vedic mantra and visual hashes for {key}")
    video = ROOT / "output" / f"{key.replace(':', '_')}_{mantra['id']}.mp4"
    try:
        render_item(mantra, video)
        check_video(video)
    except Exception:
        records[-1]["status"] = "render_failed"
        commit_history(records, f"Mark incomplete render and protect mantra from reuse: {key}")
        raise
    records[-1]["status"] = "rendered"
    commit_history(records, f"Mark validated complete video for {key}")
    ensure_tiktok_preflight(tiktok, video)
    title, description = metadata(mantra)

    # YouTube step: persisted intent first, then official resumable OAuth upload.
    update_platform(records, key, "youtube", "in_flight")
    commit_history(records, f"START YouTube upload {key}; never retry automatically")
    try:
        youtube_id = youtube.upload(video, title, description, privacy="public")
        remember_remote_id(records, key, "youtube", youtube_id)
        commit_history(records, f"Record YouTube video ID {key} before status poll")
        if youtube.confirm_public(youtube_id):
            update_platform(records, key, "youtube", "complete", remote_id=youtube_id)
        else:
            update_platform(records, key, "youtube", "uncertain", remote_id=youtube_id)
        commit_history(records, f"Record YouTube result for {key}")
    except Exception:
        if records[-1]["platforms"]["youtube"]["status"] == "in_flight":
            update_platform(records, key, "youtube", "uncertain")
            commit_history(records, f"UNKNOWN YouTube outcome; no duplicate retry: {key}")
        raise
    # Do not begin the other platform if YouTube's status remains uncertain.
    if records[-1]["platforms"]["youtube"]["status"] != "complete":
        raise PublicationBlocked("YouTube not confirmed public; TikTok is not started")

    update_platform(records, key, "tiktok", "in_flight")
    commit_history(records, f"START TikTok Direct Post {key}; no duplicate init")
    publish_id = None
    try:
        init = tiktok.initialize(video, description[:2000], "PUBLIC_TO_EVERYONE", is_aigc=True)
        publish_id = init["publish_id"]
        remember_remote_id(records, key, "tiktok", publish_id)
        commit_history(records, f"Save TikTok publish_id BEFORE upload for {key}")
        tiktok.upload(video, init["upload_url"])
        result = tiktok.poll(publish_id)
        if result and result.get("status") == "PUBLISH_COMPLETE":
            update_platform(records, key, "tiktok", "complete", remote_id=publish_id)
        else:
            update_platform(records, key, "tiktok", "uncertain", remote_id=publish_id)
        commit_history(records, f"Record TikTok reconciliation status for {key}")
    except Exception:
        if records[-1]["platforms"]["tiktok"]["status"] == "in_flight":
            update_platform(records, key, "tiktok", "uncertain", remote_id=publish_id)
            commit_history(records, f"UNKNOWN TikTok outcome; no duplicate retry {key}")
        raise

    return {"slot": key, "mantra_id": mantra["id"],
            "youtube_video_id": youtube_id, "tiktok_publish_id": publish_id,
            "platform_statuses": records[-1]["platforms"]}


def preflight() -> dict:
    history = read_history()
    catalog = load_verified()
    missing = []
    try:
        item, approved = ready_catalog(history)
        ready = {"id": item["id"], "original_color_images": len(approved["scene_hashes"])}
    except Exception as exc:
        ready = None
        missing.append(str(exc))
    env_names = (
        "ENABLE_DUAL_PUBLICATION", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN", "TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET",
        "TIKTOK_REFRESH_TOKEN", "TIKTOK_SECRET_ROTATOR_PAT",
        "TIKTOK_APP_AUDITED", "TIKTOK_CREATOR_CONSENT", "YOUTUBE_PUBLIC_APPROVED"
    )
    return {"schedule_eastern": ["07:00", "20:00"], "verified_verses": len(catalog),
            "past_reservations": len(history), "next_ready": ready,
            "missing_approvals": [name for name in env_names if not os.getenv(name)],
            "content_blockers": missing,
            "posting_live": os.getenv("ENABLE_DUAL_PUBLICATION") == "true" and ready is not None}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("preflight", "scheduled"), default="preflight")
    parser.add_argument("--slot", choices=("morning", "evening"))
    args = parser.parse_args()
    if args.mode == "preflight" or os.getenv("ENABLE_DUAL_PUBLICATION") != "true":
        print(json.dumps(preflight(), indent=2, ensure_ascii=False))
        if args.mode == "scheduled":
            print("PUBLISHING DISABLED: no uploads were attempted.")
        return
    if not args.slot:
        raise PublicationBlocked("Scheduled run needs an explicit US Eastern-time slot")
    print(json.dumps(execute_slot(args.slot), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
