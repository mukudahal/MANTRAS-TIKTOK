"""Restartable private cloud smoke worker; durable files, not an always-on server."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import time
import uuid

from .private_voice_host import HeldRuntime, verify_snapshot
from .private_voice_vault import private_root, restore, new_private_file, secret_file


def recover_references(root, archive, key):
    """Authenticate the durable backup and refuse changed cached private inputs."""
    root = private_root(root)
    restored = validated = 0
    with tempfile.TemporaryDirectory(prefix=".restore-", dir=root) as folder:
        stage = Path(folder) / "vault"
        restore(archive, key, stage)
        for directory in ("references", "profiles"):
            for path in (stage / directory).iterdir():
                destination = root / directory / path.name
                if destination.is_symlink():
                    raise ValueError("Cached private input cannot be a symlink")
                if destination.exists():
                    if not destination.is_file() or destination.stat().st_mode & 0o077:
                        raise ValueError("Cached private input must be a private file")
                    if destination.read_bytes() != path.read_bytes():
                        raise ValueError("Cached reference/profile differs from authenticated backup")
                    validated += 1
                else:
                    new_private_file(destination, path.read_bytes())
                    restored += 1
    return {"restored_files": restored, "validated_cached_files": validated}


def seed_public_model(seed, destination, qualification):
    """Optional verified public model cache; never copy personal files from a seed."""
    seed, destination = Path(seed).resolve(), Path(destination)
    verify_snapshot(seed, qualification)
    names = list(qualification["volt"]["files"])
    names += ["generation_config.json", "preprocessor_config.json", "special_tokens_map.json",
              "speech_tokenizer/preprocessor_config.json", "speech_tokenizer/configuration.json"]
    destination.mkdir(mode=0o700, exist_ok=True)
    for name in names:
        source, target = seed / name, destination / name
        if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(seed):
            raise ValueError("Invalid public snapshot seed")
        if target.exists() or target.is_symlink():
            continue  # Full destination verification below rejects changes.
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.link(source, target)
        except OSError:
            shutil.copyfile(source, target)
    return verify_snapshot(destination, qualification)


def run(root, archive, key, qualification, *, model_seed=None, smoke=True, runtime_factory=HeldRuntime):
    root = private_root(root)
    started = time.monotonic()
    previous = root / "worker-state.json"
    if previous.is_symlink() or (previous.exists() and previous.stat().st_mode & 0o077):
        raise ValueError("Worker state must be private")
    old = json.loads(previous.read_text()) if previous.exists() else {}
    recovery = recover_references(root, archive, key)
    if not (root / "model").exists():
        if model_seed:
            seed_public_model(model_seed, root / "model", qualification)
        else:
            os.environ.update(HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_DISABLE_XET="1",
                              HF_HUB_DISABLE_IMPLICIT_TOKEN="1")
            from huggingface_hub import snapshot_download
            names = list(qualification["volt"]["files"])
            names += ["generation_config.json", "preprocessor_config.json", "special_tokens_map.json",
                      "speech_tokenizer/preprocessor_config.json", "speech_tokenizer/configuration.json"]
            snapshot_download(qualification["model_repository"], revision=qualification["volt"]["revision"],
                              local_dir=str(root / "model"), allow_patterns=names, max_workers=2)
    artifacts = verify_snapshot(root / "model", qualification)
    secret_file(root / "auth.token", 32)
    results = []
    if smoke:
        runtime = runtime_factory(root, qualification)
        for language in ("nepali", "sanskrit"):
            result = runtime.benchmark(language, "नमस्ते।")
            if result.get("release_approved") is not False or result.get("status") != "HELD":
                raise ValueError("Cloud smoke worker cannot approve production audio")
            results.append({"language": language, "audio_seconds": result["audio_seconds"],
                            "generation_seconds": result["generation_seconds"], "status": "HELD"})
    report = {"status": "cloud_worker_smoke_passed" if smoke else "cloud_worker_recovery_passed",
              "run_id": uuid.uuid4().hex, "previous_run_id": old.get("run_id"),
              "recorded_at": datetime.now(timezone.utc).isoformat(),
              "platform": platform.system(), "architecture": platform.machine(),
              "recovery": recovery, "verified_model_artifacts": len(artifacts),
              "inference_rows": results, "elapsed_seconds": time.monotonic() - started,
              "release_approved": False, "publishing_enabled": False}
    temporary = root / (".worker-" + uuid.uuid4().hex + ".json")
    new_private_file(temporary, json.dumps(report, indent=2).encode())
    temporary.replace(previous)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--model-seed", type=Path)
    parser.add_argument("--recover-only", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    qualification = json.loads((Path(__file__).resolve().parents[1] / "data/voice_model_qualification.json").read_text())
    report = run(args.root, args.archive, args.key, qualification,
                 model_seed=args.model_seed, smoke=not args.recover_only)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
