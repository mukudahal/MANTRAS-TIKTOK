"""Read-only Buffer verification for the held TikTok publishing path."""

from __future__ import annotations

import json
import os
import sys
from urllib import error, request


ENDPOINT = "https://api.buffer.com"
EXPECTED_CHANNEL_ID = "6b10de418541f09ecb28be3c"
EXPECTED_HANDLE = "mukundapdahal"


class BufferPreflightError(RuntimeError):
    """A prerequisite for the held Buffer path was not verified."""


def verify_channel(api_key: str, *, opener=request.urlopen) -> dict[str, str | bool]:
    if not api_key.strip():
        raise BufferPreflightError("BUFFER_API_KEY is missing")

    query = (
        "query BufferChannelPreflight { "
        f'channel(input: {{ id: "{EXPECTED_CHANNEL_ID}" }}) '
        "{ id name displayName service isQueuePaused } }"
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
    return {"channel": "@mukundapdahal", "service": "tiktok", "queue_paused": True}


def main() -> int:
    try:
        result = verify_channel(os.getenv("BUFFER_API_KEY", ""))
    except BufferPreflightError as exc:
        print(f"Buffer preflight blocked: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
