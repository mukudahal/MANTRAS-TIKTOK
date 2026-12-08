"""Read-only Buffer verification for the held TikTok publishing path."""

from __future__ import annotations

import json
import os
import sys
from urllib import error, request


ENDPOINT = "https://api.buffer.com"
EXPECTED_CHANNEL_ID = "6b17e34b5ead0a865d5742d7"
EXPECTED_HANDLE = "mukundapdahal"


class BufferPreflightError(RuntimeError):
    """A prerequisite for the held Buffer path was not verified."""


def verify_channel(api_key: str, channel_id: str, *, opener=request.urlopen) -> dict[str, str | bool]:
    if not api_key.strip():
        raise BufferPreflightError("BUFFER_API_KEY is missing")

    if channel_id != EXPECTED_CHANNEL_ID:
        raise BufferPreflightError("BUFFER_CHANNEL_ID missing or does not match the mantra channel")

    query = (
        "query BufferChannelPreflight { "
        f'channel(input: {{ id: "{EXPECTED_CHANNEL_ID}" }}) '
        "{ id name displayName service isQueuePaused isDisconnected isLocked timezone "
        "postingSchedule { day times paused } } }"
    )
    req = request.Request(
        ENDPOINT,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with opener(req, timeout=15) as response:
            payload = json.load(response)
    except error.HTTPError as exc:
        raise BufferPreflightError(f"Buffer rejected the read-only request (HTTP {exc.code})") from None
    except (error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise BufferPreflightError(f"Buffer read-only request failed ({type(exc).__name__})") from None

    if not isinstance(payload, dict) or payload.get("errors"):
        raise BufferPreflightError("Buffer returned a GraphQL error")
    data = payload.get("data")
    channel = data.get("channel") if isinstance(data, dict) else None
    if not isinstance(channel, dict):
        raise BufferPreflightError("Target Buffer channel was not found")
    if channel.get("id") != EXPECTED_CHANNEL_ID or str(channel.get("service", "")).lower() != "tiktok":
        raise BufferPreflightError("Buffer channel ID or service does not match the approved TikTok channel")
    handles = {str(channel.get(field, "")).lower().lstrip("@") for field in ("name", "displayName")}
    if EXPECTED_HANDLE not in handles:
        raise BufferPreflightError("Buffer channel handle does not match @mukundapdahal")
    if channel.get("isQueuePaused") is not True:
        raise BufferPreflightError("Buffer queue is not paused; keep publishing on hold")
    if channel.get("isDisconnected") is not False or channel.get("isLocked") is not False:
        raise BufferPreflightError("TikTok channel disconnected, locked, or status unknown")
    if channel.get("timezone") != "Asia/Kathmandu":
        raise BufferPreflightError("Set Buffer timezone to Asia/Kathmandu")
    schedule = channel.get("postingSchedule")
    days = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
    if not isinstance(schedule, list) or len(schedule) != 7:
        raise BufferPreflightError("Expected seven daily posting schedules")
    for row in schedule:
        if not isinstance(row, dict) or row.get("day") not in days:
            raise BufferPreflightError("Missing or duplicate posting day")
        days.remove(row["day"])
        times = row.get("times")
        if row.get("paused") is not False or not isinstance(times, list) or len(times) != 2 or "06:00" not in times or "19:00" not in times:
            # Only allowlisted schedule metadata goes to logs, never raw API payloads.
            import re
            safe_times = [t for t in times if isinstance(t, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", t)] if isinstance(times, list) else []
            raise BufferPreflightError(
                f"Schedule mismatch on {row['day']}: paused={row.get('paused') is True}; "
                f"valid slots={','.join(safe_times)}; expected active 06:00,19:00 Nepal time"
            )
    return {"channel": "@mukundapdahal", "service": "tiktok", "queue_paused": True,
            "timezone": "Asia/Kathmandu", "posting_times": ["06:00", "19:00"],
            "weekly_slots": 14, "publishing_enabled": False}


def main() -> int:
    try:
        result = verify_channel(os.getenv("BUFFER_API_KEY", ""), os.getenv("BUFFER_CHANNEL_ID", ""))
    except BufferPreflightError as exc:
        print(f"Buffer preflight blocked: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
