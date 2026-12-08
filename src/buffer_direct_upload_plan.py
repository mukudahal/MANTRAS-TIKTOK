"""Pure request builders for the held Buffer direct-upload design.

No network requests, file writes, or live publishing entry point.
Callers must separately prove release eligibility, destination identity,
organization membership, credentials/scopes, and durable intent/reconciliation.
"""
from __future__ import annotations

import base64
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .buffer_preflight import EXPECTED_CHANNEL_ID

UPLOAD_ENDPOINT = "https://uploads.buffer.com/uploads"
API_ENDPOINT = "https://api.buffer.com"
MAX_SINGLE_UPLOAD = 100 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def _id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Invalid Buffer identifier")
    return value


def upload_headers(organization_id: str, byte_count: int) -> dict[str, str]:
    """Non-authentication headers for a future approved MP4 upload."""
    _id(organization_id)
    if type(byte_count) is not int or not 0 < byte_count <= MAX_SINGLE_UPLOAD:
        raise ValueError("Single-request upload must be within 100 MiB")
    def encoded(value):
        return base64.b64encode(value.encode("utf-8")).decode("ascii")
    return {
        "Tus-Resumable": "1.0.0",
        "Content-Type": "application/offset+octet-stream",
        "Upload-Length": str(byte_count),
        "Upload-Metadata": f"filename {encoded('mantra.mp4')},organizationId {encoded(organization_id)}",
    }


def scheduled_input(channel_id: str, asset_id: str, text: str, when: datetime, now: datetime) -> dict:
    """Build an explicitly scheduled input without submitting it."""
    if channel_id != EXPECTED_CHANNEL_ID:
        raise ValueError("Wrong TikTok destination")
    _id(asset_id)
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        raise ValueError("Invalid caption")
    if when.tzinfo is None or now.tzinfo is None or when <= now:
        raise ValueError("Post time must be timezone-aware and in the future")
    nepal = when.astimezone(ZoneInfo("Asia/Kathmandu"))
    if (nepal.hour, nepal.minute, nepal.second, nepal.microsecond) not in (
        (6, 0, 0, 0), (19, 0, 0, 0)
    ):
        raise ValueError("Post must match an approved Nepal slot")
    return {
        "channelId": channel_id,
        "text": text,
        "aiAssisted": True,
        "schedulingType": "automatic",
        "mode": "customScheduled",
        "dueAt": when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "assets": [{"video": {"id": asset_id}}],
    }


def available_slots(now: datetime, occupied_slots, *, queue_limit: int,
                    queue_used: int, approved_count: int) -> tuple[datetime, ...]:
    """Plan future, unoccupied Nepal slots over seven local calendar days.

    Counts must come from live destination quota/reconciliation and verified
    private inventory. This pure planner neither approves nor submits posts.
    """
    from datetime import timedelta

    def utc(value):
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("Timezone-aware datetime required")
        return value.astimezone(timezone.utc)

    now_utc = utc(now)
    if any(type(n) is not int or n < 0
           for n in (queue_limit, queue_used, approved_count)):
        raise ValueError("Nonnegative whole queue and inventory counts required")
    if queue_used > queue_limit:
        raise ValueError("Queue exceeds known capacity; reconcile first")
    zone = ZoneInfo("Asia/Kathmandu")
    occupied = {utc(slot) for slot in occupied_slots}
    if sum(slot > now_utc for slot in occupied) > queue_used:
        raise ValueError("Occupied future slots exceed reported queue usage")
    count = min(queue_limit - queue_used, approved_count)
    day = now_utc.astimezone(zone).date()
    slots = []
    for offset in range(7):
        date = day + timedelta(days=offset)
        for hour in (6, 19):
            slot = datetime(date.year, date.month, date.day, hour, tzinfo=zone).astimezone(timezone.utc)
            if slot > now_utc and slot not in occupied:
                slots.append(slot)
    return tuple(slots[:count])
