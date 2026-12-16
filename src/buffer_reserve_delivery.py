"""Private reserve -> Buffer delivery coordinator; not a renderer.

Run on one durable private host only. Explicit bootstrap is separate from
delivery; never recreate missing state during a scheduled job. No automatic
retry after uncertain upload/create, and no legacy publisher fallback.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from contextlib import closing

from .buffer_delivery_transport import upload_video, create_scheduled_post
from .buffer_preflight import verify_channel, EXPECTED_CHANNEL_ID
from .buffer_queue_watchdog import windows, list_posts, reconcile, iso, tiktok_receipt
from .devotional_caption import validate_caption
from .daily_editorial import choose, editorial_catalog, load_editorial_policy, scene_hashes
from .video_reserve import private_root, locked, _inventory, verify_media, ROOT

DB_NAME = ".buffer-delivery.sqlite3"


def initialize(root):
    """Explicit one-time bootstrap; must never be called by scheduled delivery."""
    root = private_root(root)
    with locked(root):
        path = root / DB_NAME
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE delivery (
                number INTEGER PRIMARY KEY,
                due TEXT NOT NULL UNIQUE,
                content_id TEXT NOT NULL UNIQUE,
                digest TEXT NOT NULL UNIQUE,
                editorial_key TEXT NOT NULL UNIQUE,
                canonical_text_sha256 TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('upload_intent','asset_ready','create_intent','scheduled','sent')),
                asset_id TEXT UNIQUE,
                post_id TEXT UNIQUE
            )""")
            db.commit()
        directory_fd = os.open(root, os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)


def open_ledger(root):
    path = root / DB_NAME
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("Private durable delivery ledger missing or invalid; do not recreate")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    columns = {row["name"] for row in db.execute("PRAGMA table_info(delivery)")}
    if not {"editorial_key", "canonical_text_sha256"} <= columns:
        db.close()
        raise ValueError("Ledger lacks durable editorial identities; reconcile history before delivery")
    db.execute("PRAGMA synchronous=FULL")
    return db


def _read_policy():
    return json.loads((ROOT / "data/production_style_v2.json").read_text(encoding="utf-8"))


def _historical_ids():
    records = json.loads((ROOT / "data/publication_history.json").read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Legacy history is invalid")
    ids, keys, text_hashes = set(), set(), set()
    for record in records:
        if not isinstance(record, dict) or not all(isinstance(record.get(k), str) and record[k].strip() for k in
                   ("mantra_id", "editorial_key", "canonical_text_sha256")):
            raise ValueError("Legacy publication history requires reviewed content identity")
        ids.add(record["mantra_id"])
        keys.add(record["editorial_key"])
        text_hashes.add(record["canonical_text_sha256"])
    return ids, keys, text_hashes


def deliver(root, api_key, channel_id, *, now=None, policy=None,
            probe_media=None, channel_reader=verify_channel, posts_reader=list_posts,
            uploader=upload_video, creator=create_scheduled_post):
    """Schedule only approved, distinct reserve items into vacant future slots.

    Persist every mutation intent before calling Buffer. An ambiguous result
    requires reconciliation; a subsequent invocation never retries it.
    """
    now = now or datetime.now(timezone.utc)
    default_policy = policy is None
    policy = _read_policy() if default_policy else policy
    release = policy["release"]
    if release.get("enabled") is not True or release.get("owner_authorized_auto_publish") is not True:
        raise ValueError("Production release remains held")
    if channel_id != EXPECTED_CHANNEL_ID or not api_key.strip():
        raise ValueError("Missing key or wrong destination")
    root = private_root(root)
    probe_kwargs = {} if probe_media is None else {"probe_media": probe_media}
    with locked(root), closing(open_ledger(root)) as db:
        rows = [dict(row) for row in db.execute("SELECT * FROM delivery ORDER BY number")]
        if any(row["state"] not in {"scheduled", "sent"} for row in rows):
            raise ValueError("Uncertain previous delivery; reconcile ledger before any new upload")
        channel = channel_reader(api_key, channel_id)
        if channel["queue_paused"] is not False:
            raise ValueError("Buffer queue is paused or unknown")
        past, future = windows(now)
        dates = [d for d, _ in past + future]
        unresolved = [datetime.fromisoformat(r["due"].replace("Z", "+00:00"))
                      for r in rows if r["state"] == "scheduled"]
        posts = posts_reader(api_key, min(dates + unresolved), max(dates + unresolved))
        by_id = {p["id"]: p for p in posts}
        for row in rows:
            if row["state"] != "scheduled":
                continue
            post = by_id.get(row["post_id"])
            if (not post or iso(datetime.fromisoformat(post["dueAt"].replace("Z", "+00:00"))) != row["due"]
                    or post["status"] not in {"scheduled", "sending", "sent"}):
                raise ValueError("Previously scheduled delivery missing or failed; reconcile first")
            if post["status"] == "sent":
                if tiktok_receipt(post, now) is None:
                    raise ValueError("Buffer reports sent without a verified TikTok receipt")
                db.execute("UPDATE delivery SET state='sent' WHERE number=?", (row["number"],))
                db.commit()
                row["state"] = "sent"
            elif post.get("schedulingType") != "automatic":
                raise ValueError("Previously reserved post is not set to publish automatically")
            elif datetime.fromisoformat(row["due"].replace("Z", "+00:00")) <= now:
                raise ValueError("Overdue delivery not confirmed; reconcile first")
        status = reconcile(now, posts)
        known = {r["post_id"] for r in rows}
        if any(s["future"] and any(p not in known for p in s["buffer_post_ids"]) for s in status):
            raise ValueError("Untracked future Buffer post; reconcile before delivery")
        # Never move or delete an unknown competing post.
        assigned = {pid for slot in status for pid in slot["buffer_post_ids"]}
        if any(p["status"] in {"scheduled", "sending"} and p["id"] not in assigned
               and p["id"] not in known for p in posts):
            raise ValueError("Untracked active Buffer post outside canonical slots")
        missing = {s["due_utc"] for s in status if s["future"] and s["state"] == "missing"}
        if rows and any(due <= rows[-1]["due"] for due in missing):
            raise ValueError("Gap before an existing reservation; reconcile sequence before upload")
        old_ids, old_keys, old_text_hashes = _historical_ids()
        used_ids = {r["content_id"] for r in rows} | old_ids
        used_hashes = {r["digest"] for r in rows}
        reserve = _inventory(root, **probe_kwargs)
        archived = {r["content_id"]: r for r in reserve}
        if any(r["content_id"] not in archived or any(
                   archived[r["content_id"]][reserve_field] != r[ledger_field]
                   for reserve_field, ledger_field in (("output_sha256", "digest"),
                       ("editorial_key", "editorial_key"), ("canonical_text_sha256", "canonical_text_sha256"))
               ) for r in rows):
            raise ValueError("Archived review evidence missing or changed; reconcile before delivery")
        editor = load_editorial_policy(ROOT) if default_policy else policy.get("daily_editorial")
        past_scenes = set()
        if editor is not None:
            verses, serial = editorial_catalog(editor, ROOT)
            materials = {m["key"]: m for m in verses + serial}
            if any(key.startswith("story_") for key in old_keys):
                raise ValueError("Legacy evening history requires reviewed episode reconciliation")
            for row in rows:
                archived_receipt = json.loads((root / row["content_id"] / "review.json").read_text(encoding="utf-8"))
                if row["editorial_key"] not in materials:
                    raise ValueError("Previous delivery lacks a known editorial script; reconcile before proceeding")
                past_scenes.update(scene_hashes(archived_receipt, materials[row["editorial_key"]], past_scenes))
        old_keys |= {r["editorial_key"] for r in rows}
        old_text_hashes |= {r["canonical_text_sha256"] for r in rows}
        ready = [r for r in reserve if r["content_id"] not in used_ids
                 and r["output_sha256"] not in used_hashes and r["editorial_key"] not in old_keys
                 and r["canonical_text_sha256"] not in old_text_hashes]
        if editor is not None:
            approved_ready = []
            # Validate the entire reserve before the first irreversible upload.
            # A duplicate between two unused candidates must not cause a partial
            # publication batch before the conflict is discovered.
            reserve_scenes = set(past_scenes)
            for item in ready:
                material = materials.get(item["editorial_key"])
                if material is None:
                    continue
                evidence = json.loads((root / item["content_id"] / "review.json").read_text(encoding="utf-8"))
                reserve_scenes.update(scene_hashes(evidence, material, reserve_scenes))
                approved_ready.append(item)
            ready = approved_ready

        first_policy = policy["first_post"]
        locked_first = first_policy.get("selection") != "next_unused"
        if not rows:
            required = policy["schedule"]["reserve"]["minimum_ready_before_first_release"]
            if len(ready) < required or any(sum(r["slot"] == s for r in ready) < 2
                                            for s in ("morning", "evening")):
                raise ValueError("First release requires four distinct approved videos, two per slot")
            if editor is not None and locked_first:
                first = first_policy["content_id"]
                if not any(r["content_id"] == first and r["slot"] == "morning"
                           and r["editorial_key"] == "verse_" + first for r in ready):
                    raise ValueError("Locked first mantra requires its exact verified verse identity")
        number = max((r["number"] for r in rows), default=0) + 1
        result = []
        for due, slot in future:
            if iso(due) not in missing or (rows and iso(due) <= rows[-1]["due"]):
                continue
            available = [r for r in ready if r["slot"] == slot]
            if number == 1 and locked_first:
                first = first_policy["content_id"]
                available = [r for r in available if r["content_id"] == first]
                if not available and slot == "evening":
                    continue  # the locked first post is a morning mantra
                if not available:
                    raise ValueError("Locked first mantra is not in the approved reserve")
            if not available:
                break  # preserve publication order; no speculative later slots
            if editor is not None:
                item = choose(slot, available, verses, serial, rows,
                              used_verse_keys=old_keys, allow_scheduled=True)
                if item is None:
                    break  # never fill an evening gap by skipping ahead
            else:
                item = available[0]
            folder = root / item["content_id"]
            receipt = json.loads((folder / "review.json").read_text(encoding="utf-8"))
            media = folder / "video.mp4"
            verify_media(media, receipt, **probe_kwargs)
            if editor is not None:
                current_scenes = scene_hashes(receipt, materials[item["editorial_key"]], past_scenes)
            caption = validate_caption(f"#{number:03d} " + validate_caption(receipt.get("caption")))
            # Re-check the slot immediately before creating an irreversible intent.
            live = posts_reader(api_key, due, due)
            if live:
                raise ValueError("Buffer slot no longer vacant; reconcile before delivery")
            actual_now = datetime.now(timezone.utc)
            if due <= max(now, actual_now):
                raise ValueError("Publication slot elapsed before delivery")
            db.execute(
                """INSERT INTO delivery(number,due,content_id,digest,editorial_key,canonical_text_sha256,state)
                VALUES(?,?,?,?,?,?,'upload_intent')""",
                (number, iso(due), item["content_id"], item["output_sha256"],
                 item["editorial_key"], item["canonical_text_sha256"]),
            )
            db.commit()
            asset = uploader(api_key, media.read_bytes(), item["output_sha256"])
            db.execute("UPDATE delivery SET asset_id=?,state='asset_ready' WHERE number=?", (asset, number))
            db.commit()
            # Recheck after potentially long upload; do not create a duplicate.
            if posts_reader(api_key, due, due):
                raise ValueError("Buffer slot filled after asset upload; reconcile first")
            if due <= max(now, datetime.now(timezone.utc)):
                raise ValueError("Slot elapsed during upload; retained ready asset requires reconciliation")
            db.execute("UPDATE delivery SET state='create_intent' WHERE number=?", (number,))
            db.commit()
            receipt = creator(api_key, asset, caption, due, datetime.now(timezone.utc))
            # Preserve the returned ID even when the subsequent read is uncertain.
            # A create intent with a known ID still blocks all further mutations.
            post_id = receipt["post_id"]
            db.execute("UPDATE delivery SET post_id=? WHERE number=?", (post_id, number))
            db.commit()
            actual = posts_reader(api_key, due, due)
            if (len(actual) != 1 or actual[0].get("id") != post_id
                    or actual[0].get("channelId") != channel_id
                    or actual[0].get("status") != "scheduled"
                    or actual[0].get("schedulingType") != "automatic"
                    or iso(datetime.fromisoformat(actual[0]["dueAt"].replace("Z", "+00:00"))) != iso(due)):
                raise ValueError("Created post not independently confirmed automatic at exact slot; reconcile first")
            db.execute("UPDATE delivery SET state='scheduled' WHERE number=?", (number,))
            db.commit()
            result.append({"number": number, "content_id": item["content_id"],
                           "due": iso(due), "post_id": receipt["post_id"]})
            if editor is not None:
                past_scenes.update(current_scenes)
                rows.append({"editorial_key": item["editorial_key"], "state": "scheduled", "due": iso(due)})
            ready.remove(item)
            number += 1
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Durable private reserve path")
    parser.add_argument("--initialize", action="store_true", help="One-time explicit ledger bootstrap only")
    args = parser.parse_args()
    if args.initialize:
        initialize(args.root)
        return 0
    result = deliver(args.root, os.environ.get("BUFFER_API_KEY", ""), os.environ.get("BUFFER_CHANNEL_ID", ""))
    print(json.dumps({"scheduled": result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
