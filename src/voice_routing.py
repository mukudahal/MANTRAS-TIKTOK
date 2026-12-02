"""Fail-closed routing policy for Nepali voice previews.

Cloud providers remain disabled: free credits are not proof of commercial
rights or a hard spending cap. This module does not call external APIs.
"""
import argparse
from pathlib import Path

PROVIDER_ORDER = ("creative_claw", "elevenlabs", "offline_vits")
CLOUD_BLOCKS = {
    "creative_claw": "No verified zero-charge automation contract or publication rights",
    "elevenlabs": "Free-tier commercial rights not established; no zero-charge adapter",
}


def choose_preview_backend(offline_ready: bool) -> str:
    if offline_ready is not True:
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
