"""Generate private owner-conditioned MP3 candidates, with all release gates closed."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import time

from src.private_voice_host import HeldRuntime, offline_python_connections
from src.private_voice_vault import private_root, new_private_file


def checked_reference(root, language, qualification):
    profile = root / "profiles" / ("MANTRAS_" + language.upper() + "_MASTER.json")
    if profile.is_symlink() or profile.stat().st_mode & 0o077:
        raise ValueError("Private candidate profile required")
    data = json.loads(profile.read_text())
    if (data.get("language") != language or data.get("status") != "candidate_not_activated"
            or data.get("model_revision") != qualification["volt"]["revision"]
            or data.get("release_approved") is not False):
        raise ValueError("Candidate profile does not match the pinned held model")
    reference = root / "references" / (language + "-candidate.wav")
    if (reference.is_symlink() or reference.stat().st_mode & 0o077
            or data.get("reference_file") != reference.name
            or hashlib.sha256(reference.read_bytes()).hexdigest() != data.get("reference_sha256")):
        raise ValueError("Registered owner candidate reference changed")
    return reference


def main():
    from src.owner_voice_policy import require_owner_clone_enabled
    require_owner_clone_enabled()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--model-root", required=True, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    root = private_root(args.root)
    repo = Path(__file__).resolve().parents[1]
    qualification = json.loads((repo / "data/voice_model_qualification.json").read_text())
    catalog = json.loads((repo / "data/scripture_catalog.json").read_text())["entries"]
    verse = next(row for row in catalog if row["id"] == "bhagavad_gita_2_64")
    narration = json.loads((repo / "data/gita_2_64_premium_narration.json").read_text())
    story = json.loads((repo / "data/stories/nachiketa.json").read_text())
    jobs = [("sanskrit_shloka_candidate", "sanskrit", verse["sanskrit"], 512),
            ("nepali_meaning_candidate", "nepali",
             " ".join(narration[k] for k in ("context", "meaning", "reflection")), 1024),
            ("nepali_story_excerpt_candidate", "nepali", story["beats"][0]["narration"], 1536)]
    references = {language: checked_reference(root, language, qualification)
                  for language in ("sanskrit", "nepali")}
    for name, *_ in jobs:
        if any((root / "held-output" / (name + suffix)).exists() for suffix in (".wav", ".mp3", ".txt")):
            raise ValueError("Refusing to overwrite previous owner candidates")
    runtime = HeldRuntime(args.model_root, qualification)
    runtime.load()
    import numpy as np
    import soundfile as sf
    import torch
    prompts = {}
    with offline_python_connections(), torch.inference_mode():
        for language, reference in references.items():
            prompts[language] = runtime.model.create_voice_clone_prompt(
                ref_audio=str(reference), x_vector_only_mode=True)
            embedding = root / "profiles" / ("MANTRAS_" + language.upper() + "_MASTER.embedding.npy")
            encoded = io.BytesIO()
            np.save(encoded, prompts[language][0].ref_spk_embedding.detach().float().cpu().numpy(), allow_pickle=False)
            new_private_file(embedding, encoded.getvalue())
    report = {"status": "generating_held_candidates", "rows": [], "release_approved": False,
              "exact_reference_transcripts_validated": False, "speaker_identity_validated": False,
              "pronunciation_validated": False, "publishing_enabled": False}
    report_path = root / "candidate-generation.json"
    for name, language, text, tokens in jobs:
        start = time.monotonic()
        with offline_python_connections(), torch.inference_mode():
            torch.manual_seed(314)
            wavs, rate = runtime.model.generate_voice_clone(
                text=text, language=language, voice_clone_prompt=prompts[language],
                max_new_tokens=tokens, do_sample=False)
        if not wavs or len(wavs[0]) == 0 or not np.isfinite(wavs[0]).all():
            raise ValueError("Invalid candidate audio; no fallback")
        wav = root / "held-output" / (name + ".wav")
        with wav.open("xb") as stream:
            wav.chmod(0o600)
            sf.write(stream, wavs[0], rate, format="WAV", subtype="PCM_16")
        mp3 = wav.with_suffix(".mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(wav),
                        "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)], check=True, timeout=60)
        mp3.chmod(0o600)
        new_private_file(wav.with_suffix(".txt"), text.encode())
        report["rows"].append({"name": name, "language": language, "audio_seconds": len(wavs[0]) / rate,
                               "generation_seconds": time.monotonic() - start,
                               "requested_characters": len(text), "requested_text_coverage_validated": False,
                               "mp3_bytes": mp3.stat().st_size, "status": "HELD"})
        report_path.write_text(json.dumps(report, indent=2) + "\n"); report_path.chmod(0o600)
        print(json.dumps(report["rows"][-1]), flush=True)
    report["status"] = "held_candidates_generated"
    report_path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
