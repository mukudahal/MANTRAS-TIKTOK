"""Safe manual preview and gated scheduled production.
No LIVE posting happens unless TikTok authorization/approval is separately wired.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import Config, ROOT
from .ledger import commit_or_abort, read, reserve, transition
from .mantra_registry import load_verified, select_unused
from .media import media_for_mantra
from .download_assets import prepare
from .quality import check_video
from .video_pipeline import render

def pick(items, mantra_id, history):
    if mantra_id:
        matches = [i for i in items if i["id"] == mantra_id]
        if len(matches) != 1:
            raise ValueError("Unknown verified mantra id")
        return matches[0]
    return select_unused(items, history)

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("preflight", "preview", "scheduled"), default="preflight")
    parser.add_argument("--mantra-id", default=None)
    parser.add_argument("--slot", choices=("morning", "evening"))
    parser.add_argument("--output", default=None)
    args = parser.parse_args(argv)
    cfg = Config()
    items = load_verified()
    if args.mode == "preflight":
        print(json.dumps({"verified_verses": len(items), "production_enabled": cfg.production_enabled,
                          "tiktok_publishing_enabled": cfg.publish_enabled,
                          "publishing_live": False}, indent=2))
        return 0
    if args.mode == "scheduled" and not cfg.production_enabled:
        print("Automation is disabled until voice rights, licensed media, QA and TikTok approval are complete.")
        return 0
    from .production_style import reject_legacy
    reject_legacy("legacy preview/scheduled entrypoint")
    if not items:
        print("No verified mantra entries exist. No synthetic text or repeated posts will be generated.")
        return 0
    history = read()
    mantra = pick(items, args.mantra_id if args.mode == "preview" else None, history)
    if args.mode == "scheduled":
        if os.getenv("EDGE_VOICE_USE_APPROVED", "false").lower() != "true":
            raise RuntimeError("Voice commercial-use rights and listening approval not confirmed.")
    else:
        if os.getenv("ENABLE_TTS_TEST", "false").lower() != "true":
            raise RuntimeError("Enable a nonpublishing Sagar test with ENABLE_TTS_TEST=true.")
    prepare(mantra)  # Download only source-recorded CC0/permissioned media.
    media_for_mantra(mantra)  # Never reserve without verified downloaded assets.
    if args.mode == "preview":
        target = Path(args.output or ROOT / "output" / f'{mantra["id"]}_preview.mp4')
        report = render(mantra, target, cfg)
        report["quality"] = check_video(target, minimum_seconds=1)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    if not args.slot:
        raise ValueError("Scheduled mode requires --slot")
    if os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Scheduled production requires GitHub Actions with persisted ledger")
    today = datetime.now(ZoneInfo(cfg.timezone)).date().isoformat()
    slot_key = f"{today}:{args.slot}"
    if any(h["slot_key"] == slot_key for h in history):
        print(f"Skipped existing slot: {slot_key}")
        return 0
    if cfg.publish_enabled:
        raise RuntimeError("Live TikTok posting is deliberately locked pending creator consent and API approval.")
    reserve(mantra, slot_key)
    commit_or_abort(f"Reserve never-repeated mantra for {slot_key}")
    target = Path(args.output or ROOT / "output" / f'{today}_{args.slot}.mp4')
    try:
        report = render(mantra, target, cfg)
        report["quality"] = check_video(target, minimum_seconds=1)
    except Exception:
        transition(slot_key, "render_failed")
        commit_or_abort(f"Record render failure for {slot_key}")
        raise
    transition(slot_key, "rendered")
    commit_or_abort(f"Record validated rendered video for {slot_key}")
    print(json.dumps({"slot": slot_key, **report}, ensure_ascii=False, indent=2))
    print("Video created for review. Not uploaded to TikTok.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
