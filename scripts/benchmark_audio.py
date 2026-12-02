"""Generate held, real-source audio benchmarks, never release approval."""
import hashlib
import json
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from src.chant_gate import audio_duration, sha256_file
from src.maha_v4_video import concat_audio, normalized_audio
from src.story_engine import verify_narration

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True,
                          text=True, timeout=240)


def check_measurements(seconds, lufs, peak, expected):
    if not all(math.isfinite(x) for x in (seconds, lufs, peak, expected)):
        raise ValueError("Nonfinite audio measurements")
    if seconds <= 0 or abs(seconds - expected) > .15:
        raise ValueError("Mastering changed duration")
    if abs(lufs + 14) > 1.0 or peak > -1.4:
        raise ValueError("Mastering outside tolerance (-14 +/-1 LUFS, -1.5 dBTP +0.1)")
    return {"seconds": seconds, "integrated_lufs": lufs, "true_peak_dbtp": peak}


def measure(path, expected):
    p = run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-")
    rows = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', p.stderr, re.S)
    if not rows:
        raise ValueError("Missing FFmpeg measurement")
    v = json.loads(rows[-1])
    return {**check_measurements(audio_duration(path), float(v["input_i"]),
                                 float(v["input_tp"]), expected),
            "sha256": sha256_file(path)}


def synth(text, name, out, model):
    script = out / (name + ".txt")
    script.write_text(text + "\n", encoding="utf-8")
    wav = out / (name + "-raw.wav")
    run(sys.executable, "-m", "src.voice_routing", "--script", script,
        "--vits-repo", model / "vits", "--model-dir", model, "--output", wav,
        "--ssml", out / (name + ".ssml"))
    return wav


def main():
    out = ROOT / "output" / "held-audio-benchmark"
    out.mkdir(parents=True, exist_ok=True)
    model = ROOT / "output" / "nepali-voice-cache"
    packet = out / "original-chant-review.zip"
    run(sys.executable, "scripts/prepare_chant_review.py", "--output", packet)
    with zipfile.ZipFile(packet) as z:
        original = z.read("original.wav")
        source = json.loads(z.read("source.json"))
    if hashlib.sha256(original).hexdigest() != source["sha256"]:
        raise ValueError("Original chant checksum mismatch")
    chant = out / "original-chant.wav"
    chant.write_bytes(original)
    catalog = json.loads((ROOT / "data/scripture_catalog.json").read_text(encoding="utf-8"))
    verse = next(v for v in catalog["entries"] if v["id"] == source["scripture_id"])
    if verse["verification_status"] != "verified" or verse["doctrinal_review"] != "not_required":
        raise ValueError("Verse not eligible for held evaluation")
    reflection = json.loads((ROOT / "data/gita_2_64_reflection.json").read_text(encoding="utf-8"))
    if reflection["scripture_id"] != verse["id"] or reflection["kind"] != "original_practical_reflection" or reflection["status"] != "held" or reflection["source"] != verse["scripture_evidence"]:
        raise ValueError("Invalid held commentary provenance")
    narration = synth(verse["nepali_explanation"], "gita-2-64-nepali", out, model)
    commentary = synth(reflection["text"], "gita-2-64-reflection", out, model)
    combined = out / "gita-2-64-combined-raw.wav"
    seconds = concat_audio(chant, [narration, commentary], combined, gap=.4)
    if not 30 <= seconds <= 60:
        raise ValueError(f"Morning audio must be 30–60 seconds; measured {seconds:.3f}; do not stretch or pad")
    master = out / "gita-2-64-held-master.wav"
    normalized_audio(combined, master)
    results = {"status": "HELD", "human_review": False, "release_approved": False,
               "chant_source": source, "voice": "pinned offline VITS 100k",
               "background_music": "none; no unverified music used",
               "commentary": reflection,
               "gita": {**measure(master, seconds), "morning_duration_target_met": 30 <= seconds <= 60},
               "stories": []}
    for episode in (1, 2):
        plan = json.loads(run(sys.executable, "-m", "src.story_engine", "nachiketa",
                              "--episode", episode).stdout)["episodes"][0]
        name = f"nachiketa-{episode}"
        raw = synth(plan["narration_nepali"], name, out, model)
        expected = verify_narration(raw, plan["planned_seconds"])
        master = out / (name + "-held-master.wav")
        normalized_audio(raw, master)
        results["stories"].append({"id": plan["id"], "planned_seconds": plan["planned_seconds"],
                                  **measure(master, expected)})
    if sha256_file(chant) != source["sha256"]:
        raise ValueError("Original chant changed")
    results["rights"] = ["Original recitation: see chant_source, CC BY-SA 4.0",
                         "Nepali VITS: Dragneel / Ichigo369, MIT model; Google LLC OpenSLR 43 CC BY-SA 4.0",
                         "Held evaluation outputs distributed under CC BY-SA 4.0"]
    (out / "report.json").write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n",
                                    encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
