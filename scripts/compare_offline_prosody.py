"""Held offline VITS prosody experiment, with unchanged audio acceptance."""
import json
import time
from pathlib import Path

from src.chant_gate import audio_duration, sha256_file
from src.narration_plan import plan_narration
from src.offline_voice import render_narration
from scripts.compare_audio_candidates import NAMES, OUT, PATTERNS, pinned_snapshot, transcribe
from scripts.calibrate_nepali_asr import NEPTRANS

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ((85, 450), (100, 350))


def main():
    from faster_whisper import WhisperModel
    model_dir = ROOT / "output/nepali-voice-cache"
    model, meta = pinned_snapshot("DontHash/neptrans-v4-ct2", NEPTRANS, PATTERNS)
    asr = WhisperModel(str(model), device="cpu", compute_type="int8",
                       cpu_threads=4, local_files_only=True)
    calibration = json.loads((OUT / "held-nepali-asr-calibration.json").read_text(encoding="utf-8"))
    baseline = {r["name"]: r for r in calibration["narrations"] if r["voice"] == "baseline"}
    report = {"mode": "held_offline_prosody", "release_approved": False,
              "naturalness_certified": False, "recognizer": meta,
              "recognizer_human_mean_cer": calibration["models"]["neptrans"]["human_mean_cer"],
              "rows": []}
    for name in NAMES:
        script = (OUT / (name + ".txt")).read_text(encoding="utf-8")
        plan = plan_narration(script)
        reference = " ".join(p["spoken"] for p in plan["phrases"])
        old = OUT / (name + "-raw.wav")
        if sha256_file(old) != baseline[name]["sha256"]:
            raise RuntimeError("Baseline audio hash mismatch")
        report["rows"].append({"name": name, "rate": 95, "pause_ms": 350,
                               "seconds": audio_duration(old), **baseline[name]})
        for rate, pause in PROFILES:
            plan = plan_narration(script, rate=rate, pause_ms=pause)
            if " ".join(p["spoken"] for p in plan["phrases"]) != reference:
                raise RuntimeError("Prosody variation must not alter words")
            output = OUT / f"{name}-vits-{rate}-{pause}.wav"
            started = time.monotonic()
            render_narration(plan, model_dir / "vits", model_dir, output)
            elapsed = time.monotonic() - started
            report["rows"].append({"name": name, "rate": rate, "pause_ms": pause,
                "seconds": audio_duration(output), "synthesis_seconds": elapsed,
                "sha256": sha256_file(output), **transcribe(asr, output, reference)})
    # Record evidence, never promote an experimental rate just for lower CER.
    (OUT / "held-offline-prosody.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
