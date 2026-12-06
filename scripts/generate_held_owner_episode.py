"""Render a complete cited Nepali episode in the private, held voice runtime.

This is an evaluation path, not a production voice or publishing adapter.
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
from src.story_engine import compile_story, verify_narration

RATE = 24000
MAX_TOKENS = 1536
REPO = Path(__file__).resolve().parents[1]


def episode_segments(story, plan, part):
    episodes = compile_story(story, plan)["episodes"]
    if type(part) is not int or not 1 <= part <= len(episodes):
        raise ValueError("Select an existing complete episode")
    episode = episodes[part - 1]
    scenes = ([episode["recap_scene"]] if episode["recap_scene"] else []) + episode["scenes"]
    segments = [
        {"id": f"segment-{number:02d}", "beat_id": scene["beat_id"],
         "text": scene["narration_nepali"], "budget": scene["end_seconds"] - scene["start_seconds"]}
        for number, scene in enumerate(scenes, 1)
    ]
    if "\n\n".join(s["text"] for s in segments) != episode["narration_nepali"]:
        raise ValueError("Episode narration coverage mismatch")
    return episode, segments


def checked_wave(wave, rate, budget):
    import numpy as np
    wave = np.asarray(wave)
    if rate != RATE or wave.ndim != 1 or not wave.size or not np.isfinite(wave).all():
        raise ValueError("Expected nonempty finite mono 24 kHz speech")
    if wave.size > budget * RATE:
        raise ValueError("Speech exceeds its scene budget; no truncation or retiming")
    if float(np.max(np.abs(wave))) < 0.005 or float(np.max(np.abs(wave))) >= 0.999:
        raise ValueError("Silent or potentially clipped speech")
    return wave.astype(np.float32)


def write_wav(path, wave):
    import soundfile as sf
    with path.open("xb") as stream:
        path.chmod(0o600)
        sf.write(stream, wave, RATE, format="WAV", subtype="PCM_16")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--episode", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    os.umask(0o077)
    root = private_root(args.root)
    qualification = json.loads((REPO / "data/voice_model_qualification.json").read_text())
    story, plan = [json.loads((REPO / "data" / folder / "nachiketa.json").read_text(encoding="utf-8"))
                   for folder in ("stories", "story_plans")]
    episode, segments = episode_segments(story, plan, args.episode)
    reference = checked_reference(root, "nepali", qualification)
    output = root / "held-output" / (episode["id"] + "-full-v1")
    output.mkdir(mode=0o700, exist_ok=False)
    runtime = HeldRuntime(args.model_root, qualification)
    runtime.load()
    import numpy as np
    import torch
    with offline_python_connections(), torch.inference_mode():
        prompt = runtime.model.create_voice_clone_prompt(ref_audio=str(reference), x_vector_only_mode=True)
    waves, rows = [], []
    elapsed = 0
    for segment in segments:
        with offline_python_connections(), torch.inference_mode():
            torch.manual_seed(314)
            wavs, rate = runtime.model.generate_voice_clone(
                text=segment["text"], language="nepali", voice_clone_prompt=prompt,
                max_new_tokens=MAX_TOKENS, do_sample=False)
        if not wavs or len(wavs) != 1:
            raise ValueError("Expected one generated waveform")
        wave = checked_wave(wavs[0], rate, segment["budget"])
        path = output / (segment["id"] + ".wav")
        write_wav(path, wave)
        new_private_file(path.with_suffix(".txt"), segment["text"].encode("utf-8"))
        rows.append({"id": segment["id"], "beat_id": segment["beat_id"],
                     "start_sample": elapsed, "end_sample": elapsed + len(wave),
                     "sha256": sha256(path), "requested_text_coverage_validated": False})
        elapsed += len(wave)
        waves.append(wave)
    combined = checked_wave(np.concatenate(waves), RATE, episode["planned_seconds"])
    wav = output / "episode.wav"
    write_wav(wav, combined)
    verify_narration(wav, episode["planned_seconds"])
    mp3 = output / "episode.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(wav), "-codec:a",
                    "libmp3lame", "-b:a", "192k", str(mp3)], check=True, timeout=60)
    mp3.chmod(0o600)
    verify_narration(mp3, episode["planned_seconds"])
    new_private_file(output / "episode.txt", episode["narration_nepali"].encode("utf-8"))
    report = {"status": "HELD", "episode": episode["id"], "sample_rate": RATE,
              "planned_seconds": episode["planned_seconds"], "audio_seconds": len(combined) / RATE,
              "segments": rows, "wav_sha256": sha256(wav), "mp3_sha256": sha256(mp3),
              "conditioning": "owner_reference_embedding_only",
              "exact_reference_transcripts_validated": False,
              "requested_text_coverage_validated": False, "speaker_identity_validated": False,
              "pronunciation_validated": False, "release_approved": False,
              "publishing_enabled": False}
    new_private_file(output / "held-report.json", json.dumps(report, indent=2).encode())
    print(json.dumps({"status": "HELD", "episode": episode["id"],
                      "audio_seconds": report["audio_seconds"], "segments": len(rows),
                      "release_approved": False}))


if __name__ == "__main__":
    main()
