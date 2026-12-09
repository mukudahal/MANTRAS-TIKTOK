"""Reconcile actual Buffer posts, not just workflow exit status.

Read-only until a validated renderer and durable uploader are available.
No API mutations, queue edits, or legacy direct-platform publication.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from .buffer_preflight import (
    EXPECTED_CHANNEL_ID, BufferPreflightError, _read_query, verify_channel,
)
from urllib import request

ORG = "676b949ec7e5d2b8f8351852"
EASTERN = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
STATUS = {"draft", "needs_approval", "scheduled", "sending", "sent", "error"}


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_time(value):
    if not isinstance(value, str):
        raise ValueError("Buffer dueAt is missing")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Buffer dueAt is not timezone-aware")
    return result.astimezone(timezone.utc)


def windows(now):
    if now.tzinfo is None:
        raise ValueError("Timezone-aware current time required")
    local = now.astimezone(EASTERN)
    today = local.date()
    all_slots = [
        (datetime.combine(today + timedelta(days=offset), datetime.min.time(),
                          tzinfo=EASTERN).replace(hour=hour), name)
        for offset in range(-1, 4)
        for hour, name in ((7, "morning"), (20, "evening"))
    ]
    # Recent slots remain observable for a full day; report a grace period as
    # awaiting_confirmation, never falsely count an overdue queued post as sent.
    past = [(d, s) for d, s in all_slots
            if now - timedelta(hours=24) <= d <= now]
    future = [(d, s) for d, s in all_slots if d > now][:4]
    return past, future


def list_posts(api_key, start, end, *, opener=request.urlopen):
    query = (
        'query MantraDeliveryWatchdog { posts(first: 100, input: {'
        f'organizationId: "{ORG}", filter: {{channelIds: ["{EXPECTED_CHANNEL_ID}"], '
        f'dueAt: {{start: "{iso(start)}", end: "{iso(end)}"}} '
        'status: [draft, needs_approval, scheduled, sending, sent, error]}}) '
        '{ pageInfo { hasNextPage } edges { node { id channelId dueAt status } } } }'
    )
    data = _read_query(api_key, query, opener)
    page = data.get("posts") if isinstance(data, dict) else None
    if not isinstance(page, dict) or page.get("pageInfo", {}).get("hasNextPage") is not False:
        raise BufferPreflightError("Incomplete Buffer post results; reconcile before proceeding")
    edges = page.get("edges")
    if not isinstance(edges, list):
        raise BufferPreflightError("Malformed Buffer post results")
    posts = []
    seen = set()
    for edge in edges:
        post = edge.get("node") if isinstance(edge, dict) else None
        if (not isinstance(post, dict) or post.get("channelId") != EXPECTED_CHANNEL_ID
                or post.get("status") not in STATUS or not isinstance(post.get("id"), str)
                or not post["id"] or post["id"] in seen):
            raise BufferPreflightError("Unexpected or duplicate Buffer post record")
        seen.add(post["id"])
        parse_time(post.get("dueAt"))
        posts.append(post)
    return posts


def reconcile(now, posts):
    past, future = windows(now)
    result = []
    for due, name in past + future:
        same = [p for p in posts if parse_time(p.get("dueAt")) == due.astimezone(timezone.utc)]
        if len(same) > 1:
            state = "duplicate"
        elif not same:
            state = "missing"
        elif same[0]["status"] == "sent":
            state = "sent"
        elif due > now and same[0]["status"] == "scheduled":
            state = "scheduled"
        elif (due <= now and now - due < timedelta(minutes=20)
              and same[0]["status"] in {"scheduled", "sending"}):
            state = "awaiting_confirmation"
        else:
            state = "not_delivered_" + same[0]["status"]
        result.append({
            "slot": due.strftime("%Y-%m-%d") + ":" + name,
            "due_eastern": due.isoformat(),
            "due_utc": iso(due),
            "state": state,
            "future": due > now,
            "buffer_post_ids": [p["id"] for p in same],
        })
    return result


def run(now, api_key, channel_id, *, opener=request.urlopen):
    channel = verify_channel(api_key, channel_id, opener=opener)
    past, future = windows(now)
    targets = past + future
    posts = list_posts(api_key, targets[0][0], targets[-1][0], opener=opener)
    results = reconcile(now, posts)
    policy = json.loads((ROOT / "data/production_style_v2.json").read_text())
    blockers = []
    if channel["queue_paused"]:
        blockers.append("Buffer queue paused")
    if not policy["release"]["enabled"]:
        blockers.append("Production release disabled: validated renderer/media and durable uploader outstanding")
    for slot in results:
        expected = {"scheduled"} if slot["future"] else {"sent", "awaiting_confirmation"}
        if slot["state"] not in expected:
            blockers.append(slot["slot"] + ": " + slot["state"])
    return {
        "mode": "read_only_watchdog",
        "reserve_target": 4,
        "reserve_scheduled": sum(s["future"] and s["state"] == "scheduled" for s in results),
        "reserve_shortfall": 4 - sum(s["future"] and s["state"] == "scheduled" for s in results),
        "replenishment_required": [s["slot"] for s in results if s["future"] and s["state"] == "missing"],
        "manual_reconciliation_required": [s["slot"] for s in results if s["future"] and s["state"] not in {"scheduled", "missing"}],
        "slots": results,
        "blockers": blockers,
        "uploads_attempted": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("preflight", "prepare", "scheduled"),
                        default="preflight")
    args = parser.parse_args()
    try:
        result = run(datetime.now(timezone.utc), os.getenv("BUFFER_API_KEY", ""),
                     os.getenv("BUFFER_CHANNEL_ID", ""))
    except (BufferPreflightError, ValueError) as exc:
        print("Buffer reconciliation blocked: " + str(exc))
        return 1
    print(json.dumps(result, indent=2))
    return int(args.mode != "preflight" and bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
