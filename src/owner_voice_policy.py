"""Current owner choice: male chanting/narration; owner cloning is discontinued.

The former owner-only policy is superseded. Only the explicitly selected male
Sagar listening preview is enabled; public production rights/quality stay gated.
"""
import hashlib
import json
from pathlib import Path

MALE_PREVIEW_VOICE = "ne-NP-SagarNeural"


class OwnerVoiceUnavailable(RuntimeError):
    pass


def block_unverified_voice(backend: str) -> None:
    raise OwnerVoiceUnavailable(
        f"Male-only voice policy: {backend} is not an approved production adapter. "
        "No paid or female fallback. Owner cloning is discontinued."
    )


def require_male_preview(voice: str, preview_only: bool, text: str = "") -> None:
    if preview_only is not True or voice != MALE_PREVIEW_VOICE:
        block_unverified_voice("unapproved narrator or non-preview generation")
    direction = json.loads((Path(__file__).resolve().parents[1] / "data/audio_direction.json").read_text())
    authorized = direction.get("sagar_preview_authorized_text_sha256", [])
    if hashlib.sha256(text.encode()).hexdigest() not in authorized:
        raise OwnerVoiceUnavailable("Sagar narration text transfer requires owner authorization")


def require_owner_clone_enabled() -> None:
    raise OwnerVoiceUnavailable("Owner cloning is discontinued by the owner; do not use recordings or embeddings")
