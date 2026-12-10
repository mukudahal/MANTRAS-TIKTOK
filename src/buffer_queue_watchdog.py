"""Reconcile actual Buffer posts, not just workflow exit status.

Read-only until a validated renderer and durable uploader are available.
No API mutations, queue edits, or legacy direct-platform publication.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
import re
from pathlib import Path
from zoneinfo import ZoneInfo

from .buffer_preflight import (
    EXPECTED_CHANNEL_ID, EXPECTED_HANDLE, BufferPreflightError, _read_query, verify_channel,
)
from urllib import request
from urllib.parse import urlsplit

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
    if now.utcoffset() is None:
        raise ValueError("Timezone-aware current time required")
    now = now.astimezone(timezone.utc)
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
        '{ pageInfo { hasNextPage } edges { node { id channelId dueAt status schedulingType sentAt externalLink } } } }'
    )
    data = _read_query(api_key, query, opener)
    page = data.get("posts") if isinstance(data, dict) else None
    page_info = page.get("pageInfo") if isinstance(page, dict) else None
    if not isinstance(page_info, dict) or page_info.get("hasNextPage") is not False:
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


def tiktok_receipt(post, now):
    if post.get("status") != "sent":
        return None
    link = post.get("externalLink")
    if not isinstance(link, str):
        return None
    try:
        parsed = urlsplit(link)
        sent_at = parse_time(post.get("sentAt"))
        due_at = parse_time(post.get("dueAt"))
    except ValueError:
        return None
    if (parsed.scheme != "https" or parsed.netloc.lower() not in {"www.tiktok.com", "tiktok.com", "m.tiktok.com"}
            or due_at > sent_at or sent_at > now.astimezone(timezone.utc)):
        return None
    match = re.fullmatch(r"/@([a-zA-Z0-9_.]+)/video/([0-9]{10,30})/?", parsed.path)
    if not match or match[1].casefold() != EXPECTED_HANDLE.casefold():
        return None
    return {"tiktok_video_id": match[2], "sent_at": iso(sent_at)}


def reconcile(now, posts):
    past, future = windows(now)
    result = []
    for due, name in past + future:
        same = [p for p in posts if parse_time(p.get("dueAt")) == due.astimezone(timezone.utc)]
        receipt = None
        if len(same) > 1:
            state = "duplicate"
        elif not same:
            state = "missing"
        elif same[0]["status"] == "sent":
            receipt = tiktok_receipt(same[0], now)
            state = "sent" if receipt else "sent_unverified"
        elif same[0]["status"] in {"scheduled", "sending"} and same[0].get("schedulingType") != "automatic":
            state = "not_automatic"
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
            "tiktok_receipt": receipt,
        })
    return result


def assess(now, posts, channel, policy):
    release = policy.get("release") if isinstance(policy, dict) else None
    if not isinstance(release, dict) or type(release.get("enabled")) is not bool:
        raise ValueError("Invalid production release policy")
    enabled = release["enabled"]
    reason = release.get("reason")
    if not enabled and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError("Disabled production release requires an explicit reason")

    slots = reconcile(now, posts)
    findings = ["Buffer queue paused"] if channel["queue_paused"] else []
    unscheduled = [s for s in slots if s["future"] and s["state"] == "missing"]
    if enabled:
        for slot in slots:
            expected = {"scheduled"} if slot["future"] else {"sent", "awaiting_confirmation"}
            if slot["state"] not in expected:
                findings.append(slot["slot"] + ": " + slot["state"])
    else:
        # Empty slots are intentional while held. Active posts and failed or
        # duplicate deliveries still require reconciliation, never a retry.
        for slot in slots:
            if slot["state"] not in {"missing", "sent"}:
                findings.append(slot["slot"] + ": " + slot["state"])
        assigned = {post_id for slot in slots for post_id in slot["buffer_post_ids"]}
        if any(p["id"] not in assigned and p["status"] in {"scheduled", "sending"}
               for p in posts):
            findings.append("Active Buffer posts outside reserved slots during hold")

    scheduled = sum(s["future"] and s["state"] == "scheduled" for s in slots)
    return {
        "mode": "read_only_watchdog",
        "release_state": "enabled" if enabled else "held",
        "release_hold_reason": None if enabled else reason,
        "watchdog_healthy": not findings,
        "release_slots_healthy": enabled and not findings,
        "reserve_target": 4,
        "reserve_scheduled": scheduled,
        "reserve_shortfall": 4 - scheduled,
        "replenishment_required": [s["slot"] for s in unscheduled] if enabled else [],
        "manual_reconciliation_required": [
            s["slot"] for s in slots
            if (enabled and s["future"] and s["state"] not in {"scheduled", "missing"})
            or (not enabled and s["state"] not in {"missing", "sent"})
        ],
        "slots": slots,
        "blockers": findings,
        "uploads_attempted": 0,
    }


def run(now, api_key, channel_id, *, opener=request.urlopen):
    channel = verify_channel(api_key, channel_id, opener=opener)
    past, future = windows(now)
    targets = past + future
    posts = list_posts(api_key, targets[0][0], targets[-1][0], opener=opener)
    policy = json.loads((ROOT / "data/production_style_v2.json").read_text())
    return assess(now, posts, channel, policy)


def exit_status(result, mode):
    # Diagnostics never bypass the held-release checks. Enabled preflight
    # still reports missing reserve slots without dispatching anything.
    if result["release_state"] == "held":
        return int(not result["watchdog_healthy"])
    return int(mode != "preflight" and not result["watchdog_healthy"])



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
    if result["release_state"] == "held":
        summary = (
            "### Mantras release on hold\n\n"
            "This run checked Buffer only. No media was produced, queued, or uploaded.\n"
        )
        if result["blockers"]:
            summary += "\nBuffer discrepancies require review; see the watchdog output.\n"
        if summary_path := os.getenv("GITHUB_STEP_SUMMARY"):
            with open(summary_path, "a", encoding="utf-8") as stream:
                stream.write(summary)
    return exit_status(result, args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
