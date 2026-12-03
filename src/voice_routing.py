"""Fail-closed routing policy for Nepali voice previews.

Cloud providers remain disabled: free credits are not proof of commercial
rights or a hard spending cap. This module does not call external APIs.
"""
import argparse
from pathlib import Path

PROVIDER_ORDER = ("creative_claw", "elevenlabs", "offline_vits")
CLOUD_BLOCKS = {
    "creative_claw": "Finite credits; no verified free balance or unattended zero-charge adapter",
    "elevenlabs": "Free plan is noncommercial and requires attribution; no zero-charge production adapter",
}


def preview_routing_report(offline_ready: bool) -> list[dict]:
    """Ordered decisions for the currently implemented, local-only preview.
    
    Do not infer current credit balance from a historical check. Cloud
    providers cannot be enabled by setting a flag; a verified adapter is
    required before any external generation.
    """
    return [
        {"provider": name, "decision": "skipped", "reason": CLOUD_BLOCKS[name]}
        for name in PROVIDER_ORDER[:-1]
    ] + [{"provider": "offline_vits",
          "decision": "selected" if offline_ready is True else "unavailable",
          "reason": "Local evaluation; independent audio and rights checks still required"}]


def choose_preview_backend(offline_ready: bool) -> str:
    if preview_routing_report(offline_ready)[-1]["decision"] != "selected":
        raise RuntimeError("Offline voice unavailable; no paid or unverified fallback")
    return "offline_vits"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vits-repo", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ssml", type=Path)
    parser.add_argument("--rate", type=int, default=95)
    parser.add_argument("--pause-ms", type=int, default=350)
    args = parser.parse_args()
    choose_preview_backend(
        args.vits_repo.is_dir()
        and (args.model_dir / "G_100000.pth").is_file()
        and (args.model_dir / "nepali_base.json").is_file()
    )
    from .offline_voice import main as offline_main
    forwarded = ["--vits-repo", str(args.vits_repo), "--model-dir", str(args.model_dir),
                 "--script", str(args.script), "--output", str(args.output),
                 "--rate", str(args.rate), "--pause-ms", str(args.pause_ms)]
    if args.ssml:
        forwarded += ["--ssml", str(args.ssml)]
    offline_main(forwarded)


if __name__ == "__main__":
    main()
