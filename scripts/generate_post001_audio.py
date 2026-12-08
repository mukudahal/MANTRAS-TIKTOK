"""Generate the exact Post #001 owner-conditioned soundtrack privately.

This is a held candidate, not voice validation or authorization to publish.
Run only on the qualified private worker with its pinned model snapshot.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from scripts.generate_owner_voice_candidates import checked_reference
from src.private_voice_host import HeldRuntime, offline_python_connections
from src.private_voice_vault import private_root, new_private_file

REPO = Path(__file__).resolve().parents[1]
RATE = 24000


def planned_text(plan, catalog):
    row = next(r for r in catalog if r["id"] == plan["id"])
    if plan["id"] != "rigveda_3_62_10" or row["sanskrit"] != plan["sanskrit"]:
        raise ValueError("Post #001 must match the verified Gayatri verse")
    if plan["traditional_invocation"] in plan["sanskrit"]:
        raise ValueError("Invocation must remain separate from the Rigveda verse")
    # Recite the source verse only; liturgical prefix requires separate review.
    text = plan["nepali_narration"].strip()
    marker = "यसको व्यावहारिक सन्देश हो"
    if text.count(marker) != 1:
        raise ValueError("Expected a separately identified practical reflection")
    meaning, reflection = text.split(marker)
    return [("chant", "sanskrit", plan["sanskrit"], 768),
            ("meaning", "nepali", meaning.strip(), 1536),
            ("reflection", "nepali", marker + reflection, 1024)]


def validate_wave(wave, rate):
    import numpy as np
    a = np.asarray(wave, dtype=np.float32)
    if rate != RATE or a.ndim != 1 or len(a) < RATE or not np.isfinite(a).all():
        raise ValueError("Expected complete finite mono 24 kHz speech")
    peak = float(np.max(np.abs(a)))
    if not .005 <= peak < .999 or len(a) > 60 * RATE:
        raise ValueError("Silent, clipped or excessive-duration voice candidate")
    return a


def generate(root, model_root):
    import numpy as np
    import soundfile as sf
    import torch
    root = private_root(root)
    qualification = json.loads((REPO / "data/voice_model_qualification.json").read_text())
    plan = json.loads((REPO / "data/gayatri_rebuild_plan.json").read_text())
    catalog = json.loads((REPO / "data/verified_mantras.json").read_text())
    jobs = planned_text(plan, catalog)
    refs = {lang: checked_reference(root, lang, qualification)
            for lang in ("sanskrit", "nepali")}
    output = root / "held-output" / "post001-gayatri-v1"
    if output.exists() or output.is_symlink():
        raise ValueError("Existing generation must be reviewed; no overwrite")
    runtime = HeldRuntime(model_root, qualification)
    runtime.load()
    output.mkdir(mode=0o700, exist_ok=False)
    rows, waves = [], []
    prompts = {}
    for lang, reference in refs.items():
        with offline_python_connections(), torch.inference_mode():
            prompts[lang] = runtime.model.create_voice_clone_prompt(
                ref_audio=str(reference), x_vector_only_mode=True)
    for name, language, text, max_tokens in jobs:
        with offline_python_connections(), torch.inference_mode():
            torch.manual_seed(314)
            wavs, rate = runtime.model.generate_voice_clone(
                text=text, language=language, voice_clone_prompt=prompts[language],
                max_new_tokens=max_tokens, do_sample=False)
        if not wavs or len(wavs) != 1:
            raise ValueError("Expected exactly one generated waveform")
        wave = validate_wave(wavs[0], rate)
        path = output / (name + ".wav")
        with path.open("xb") as stream:
            path.chmod(0o600)
            sf.write(stream, wave, RATE, format="WAV", subtype="PCM_16")
        new_private_file(path.with_suffix(".txt"), text.encode("utf-8"))
        rows.append({"segment": name, "language": language, "seconds": len(wave)/RATE,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "spoken_text_verified": False})
        waves.append(wave)
    # Preserve every generated sample; never compress the sacred recitation to fit.
    gap = np.zeros(int(.4 * RATE), dtype=np.float32)
    combined = np.concatenate([waves[0], gap, waves[1], gap, waves[2]])
    if not 30 <= len(combined)/RATE <= 60:
        raise ValueError("Full morning narration outside 30–60s; review, never truncate")
    raw = output / "narration.wav"
    with raw.open("xb") as stream:
        raw.chmod(0o600)
        sf.write(stream, combined, RATE, format="WAV", subtype="PCM_16")
    mastered = output / "mastered.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(raw),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-ac", "2", "-c:a", "pcm_s16le", str(mastered)],
                   check=True, timeout=120)
    mastered.chmod(0o600)
    report = {"status": "HELD", "post_number": 1, "content_id": plan["id"],
              "model_revision": qualification["volt"]["revision"],
              "conditioning": "owner_reference_embedding_only",
              "segments": rows, "duration_seconds": len(combined)/RATE,
              "mastered_sha256": hashlib.sha256(mastered.read_bytes()).hexdigest(),
              "exact_reference_transcript_validated": False,
              "owner_identity_validated": False, "pronunciation_validated": False,
              "release_approved": False, "publishing_enabled": False}
    new_private_file(output / "report.json", json.dumps(report, indent=2).encode())
    return {"status": "HELD", "post_number": 1, "duration_seconds": report["duration_seconds"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    print(json.dumps(generate(args.root, args.model_root)))


if __name__ == "__main__":
    main()
