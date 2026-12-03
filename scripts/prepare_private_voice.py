"""Prepare/verify the pinned public model in an external private root; no audio."""
import argparse
import json
import os
from pathlib import Path

from src.private_voice_vault import private_root, secret_file, backup, restore
from src.private_voice_host import verify_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download")
    commands.add_parser("verify")
    save = commands.add_parser("backup")
    save.add_argument("--output", type=Path, required=True)
    save.add_argument("--key", type=Path, required=True)
    recover = commands.add_parser("restore")
    recover.add_argument("--archive", type=Path, required=True)
    recover.add_argument("--key", type=Path, required=True)
    recover.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    root = private_root(args.root)
    if args.command == "backup":
        print(json.dumps(backup(root, args.output, args.key)))
        return
    if args.command == "restore":
        print(json.dumps(restore(args.archive, args.key, args.destination)))
        return
    qualification = json.loads((Path(__file__).resolve().parents[1] / "data/voice_model_qualification.json").read_text())
    if args.command == "download":
        os.environ.update(HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_DISABLE_XET="1")
        from huggingface_hub import snapshot_download
        names = list(qualification["volt"]["files"])
        names += ["generation_config.json", "preprocessor_config.json", "special_tokens_map.json",
                  "speech_tokenizer/preprocessor_config.json", "speech_tokenizer/configuration.json"]
        snapshot_download(qualification["model_repository"], revision=qualification["volt"]["revision"],
                          local_dir=str(root / "model"), allow_patterns=names, max_workers=2)
    rows = verify_snapshot(root / "model", qualification)
    secret_file(root / "auth.token", 32)
    print(json.dumps({"verified_artifacts": len(rows), "weights_verified": True,
                      "release_approved": False, "persistent_host_verified": False}))


if __name__ == "__main__":
    main()
