"""Private-worker intake and rolling reserve delivery, never auto-approves media.

A trusted external production/review process must create each inbox bundle.
The worker preserves incomplete/ambiguous state and never initializes a ledger.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil

from .buffer_reserve_delivery import (DB_NAME, _historical_ids, _read_policy,
                                      deliver, open_ledger)
from .daily_editorial import editorial_catalog, load_editorial_policy, scene_hashes
from .video_reserve import (private_root, locked, _inventory, verify_media,
                            stage, probe, ROOT)


def review_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("Private regular review and media files required")
    return path


def tick(root, *, api_key="", channel_id="", probe_media=probe,
         delivery=deliver, policy=None):
    root = private_root(root)
    inbox = private_root(root / "approved-inbox")
    reserve = private_root(root / "reserve")
    policy = _read_policy() if policy is None else policy
    old_ids, old_keys, old_hashes = _historical_ids()
    verses, serial = editorial_catalog(load_editorial_policy(ROOT), ROOT)
    materials = {x["key"]: x for x in verses + serial}
    with locked(root):
        ledger_path = reserve / DB_NAME
        rows = []
        if ledger_path.exists() or ledger_path.is_symlink():
            with closing(open_ledger(reserve)) as db:
                rows = [dict(r) for r in db.execute("SELECT * FROM delivery")]
        elif policy["release"]["enabled"]:
            raise ValueError("Live delivery requires existing durable ledger")
        with locked(reserve):
            existing = _inventory(reserve, probe_media=probe_media)
        archived = {x["content_id"]: x for x in existing}
        staged = 0
        for folder in sorted(inbox.iterdir()):
            if folder.name.startswith("."):
                continue
            if folder.is_symlink() or not folder.is_dir() or folder.stat().st_mode & 0o077:
                raise ValueError("Private inbox bundles required")
            media = review_file(folder / "video.mp4")
            receipt = json.loads(review_file(folder / "review.json").read_text())
            item = verify_media(media, receipt, probe_media=probe_media)
            ident = item["content_id"]
            if ident != folder.name:
                raise ValueError("Inbox bundle identity mismatch")
            if ident in archived:
                if item != archived[ident]:
                    raise ValueError("Existing approved bundle differs")
                continue
            if (ident in old_ids or item["editorial_key"] in old_keys
                    or item["canonical_text_sha256"] in old_hashes):
                raise ValueError("Historical duplicate in approved inbox")
            material = materials.get(item["editorial_key"])
            if material is None:
                raise ValueError("Unknown approved editorial identity")
            scene_hashes(receipt, material)
            stage(reserve, media, receipt, probe_media=probe_media)
            archived[ident] = item
            staged += 1
        consumed = {r["content_id"] for r in rows}
        ready = [x for x in archived.values()
                 if x["content_id"] not in consumed | old_ids
                 and x["editorial_key"] not in old_keys
                 and x["canonical_text_sha256"] not in old_hashes]
        scheduled = []
        if policy["release"]["enabled"]:
            # Use the checked-in policy in delivery. Never override release
            # checks, slot ordering, destination, or uncertain mutation state.
            scheduled = delivery(reserve, api_key, channel_id)
        newly = {x["content_id"] for x in scheduled}
        counts = {s: sum(x["slot"] == s and x["content_id"] not in newly
                        for x in ready) for s in ("morning", "evening")}
        return {"staged": staged, "ready_unqueued": counts,
                "newly_scheduled": scheduled,
                "release_enabled": policy["release"]["enabled"],
                "generation_connected": False,
                "replenish_unqueued": {s: max(0, 2-n) for s, n in counts.items()}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    a = p.parse_args()
    os.umask(0o077)
    print(json.dumps(tick(a.root, api_key=os.getenv("BUFFER_API_KEY", ""),
                          channel_id=os.getenv("BUFFER_CHANNEL_ID", "")), indent=2))


if __name__ == "__main__":
    main()
