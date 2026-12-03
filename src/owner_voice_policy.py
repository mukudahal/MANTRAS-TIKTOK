"""Owner-only narration hold until a private, validated clone adapter exists.

No environment flag, provider gender label, or local model installation proves
speaker identity. Historical synthesis implementations must not be fallbacks.
"""


class OwnerVoiceUnavailable(RuntimeError):
    pass


def block_unverified_voice(backend: str) -> None:
    raise OwnerVoiceUnavailable(
        f"Owner-only voice required; {backend} is not a validated owner clone. "
        "No paid or unrelated voice fallback. Private Sanskrit and Nepali "
        "clone adapters and automatic accuracy validation remain pending."
    )
