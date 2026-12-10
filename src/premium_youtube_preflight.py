"""Verify the exact devotional YouTube destination without uploading.

The configured channel ID must be supplied by the owner, never inferred
from another project. An OAuth account without read permission fails closed.
"""
from __future__ import annotations

import argparse
import json
import os
import re


def verify_channel(api, expected_channel_id):
    if not isinstance(expected_channel_id, str) or not re.fullmatch(
            r"UC[A-Za-z0-9_-]{22}", expected_channel_id):
        raise ValueError("Configure the exact devotional YouTube channel ID")
    response = api.channels().list(part="id,snippet", mine=True).execute()
    items = response.get("items")
    if (not isinstance(items, list) or len(items) != 1
            or response.get("nextPageToken")
            or items[0].get("id") != expected_channel_id):
        raise ValueError("Authenticated YouTube channel does not match the approved destination")
    return {"channel_id": expected_channel_id, "verified": True,
            "uploads_attempted": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    expected = os.environ.get("MANTRAS_YOUTUBE_CHANNEL_ID", "")
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", expected):
        parser.error("MANTRAS_YOUTUBE_CHANNEL_ID is missing or invalid")
    from .youtube_api import YouTubePublisher
    try:
        result = verify_channel(YouTubePublisher().api, expected)
    except Exception as exc:
        # API exceptions can contain request details. Never print them.
        parser.error("YouTube verification blocked: " + type(exc).__name__)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
