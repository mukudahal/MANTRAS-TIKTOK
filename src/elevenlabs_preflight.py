"""Read-only ElevenLabs account/quota check, never generate speech."""
import json
import os
import sys
from urllib import error, request


def summarize(data):
    used, limit = data.get("character_count"), data.get("character_limit")
    if type(used) is not int or type(limit) is not int or used < 0 or limit < 0:
        raise ValueError("Invalid subscription quota response")
    tier = data.get("tier")
    return {
        "key_valid": True,
        "tier": tier if tier in ("free", "starter", "creator", "pro", "scale", "business", "enterprise") else "unrecognized",
        "remaining_characters": max(0, limit - used),
        "can_extend_limit": data.get("allowed_to_extend_character_limit") is True,
        "usage_billing_enabled": data.get("can_use_usage_based_billing") is True,
        "generation_enabled": False,
        "public_release_approved": False,
    }


def main():
    key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not key:
        print("ElevenLabs preflight: secret missing", file=sys.stderr)
        return 1
    req = request.Request("https://api.elevenlabs.io/v1/user/subscription",
                          headers={"xi-api-key": key, "Accept": "application/json"})
    try:
        with request.urlopen(req, timeout=20) as response:
            data = json.loads(response.read(1024 * 1024))
        print(json.dumps(summarize(data), sort_keys=True))
    except error.HTTPError as exc:
        print(f"ElevenLabs preflight blocked: HTTP {exc.code}; check key and subscription read permission", file=sys.stderr)
        return 1
    except (error.URLError, TimeoutError, OSError, ValueError, AttributeError) as exc:
        print(f"ElevenLabs preflight blocked: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
