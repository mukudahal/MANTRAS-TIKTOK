"""Held-only same-script voice comparison and Sanskrit negative controls."""
import io
import json
import subprocess
import time
import wave
from unittest.mock import patch
from pathlib import Path

from src.automated_audio_qa import error_rate, narration_result, normalized
from src.chant_gate import audio_duration, sha256_file
from src.narration_plan import plan_narration
from scripts.screen_audio import sanskrit_tokens

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/held-audio-benchmark"
NAMES = ("gita-2-64-nepali", "gita-2-64-reflection", "nachiketa-1", "nachiketa-2")
PATTERNS = ["config.json", "model.bin", "tokenizer.json", "vocabulary.*", "preprocessor_config.json"]


def pinned_snapshot(repo, revision, patterns):
    from huggingface_hub import snapshot_download
    path = Path(snapshot_download(repo, revision=revision, allow_patterns=patterns))
    if path.name != revision:
        raise RuntimeError("Unexpected model revision")
    return path, {"repository": repo, "revision": path.name,
                  "files": {p.name: sha256_file(p) for p in path.iterdir() if p.is_file()}}


def pinned_kala_download(snapshot, repo_id, filename=None, **kwargs):
    """Resolve package requests only from the verified local model snapshot."""
    if repo_id != "ampixa/real-nepali-v0.2-kala":
        raise RuntimeError("Unexpected Kala model repository")
    if filename is None:
        return str(snapshot)
    if Path(filename).name != filename or filename not in {
        "real_nepali_v02_kala.fp32.onnx", "config.json", "speaker_id_map.json", "README.md"
    }:
        raise RuntimeError("Unexpected Kala model filename")
    path = snapshot / filename
    if not path.is_file():
        raise RuntimeError("Pinned Kala model asset is missing: " + filename)
    return str(path)


def candidate_audio(script, output, speaker):
    import kala_tts
    plan = plan_narration(script)
    start = time.monotonic()
    with wave.open(str(output), "wb") as dest:
        dest.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        for phrase in plan["phrases"]:
            data = kala_tts.synthesize(phrase["spoken"], speaker=speaker, speed=0.95)
            with wave.open(io.BytesIO(data), "rb") as src:
                if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (1, 2, 22050):
                    raise RuntimeError("Unexpected candidate format")
                if not src.getnframes():
                    raise RuntimeError("Empty candidate phrase")
                dest.writeframes(src.readframes(src.getnframes()))
            dest.writeframes(bytes(2 * round(22050 * phrase["pause_ms"] / 1000)))
    return time.monotonic() - start


def transcribe(recognizer, path, reference):
    segments, _ = recognizer.transcribe(str(path), language="ne", task="transcribe",
                                        temperature=0, beam_size=5, condition_on_previous_text=False,
                                        repetition_penalty=1.1, no_repeat_ngram_size=3)
    rows = list(segments)
    hypothesis = " ".join(s.text for s in rows)
    return {"hypothesis": hypothesis, **narration_result(reference, hypothesis,
                [s.avg_logprob for s in rows], [s.no_speech_prob for s in rows])}


def main():
    from faster_whisper import WhisperModel
    # Resolve immutable model assets; never depend on the moving main branch.
    kala_repo = "ampixa/real-nepali-v0.2-kala"
    kala, kala_meta = pinned_snapshot(kala_repo, "90a66e818fbb4e19a8ba9b191da422a70e46a296", ["*.onnx", "*.onnx.json", "*.json", "README.md"])
    small, small_meta = pinned_snapshot("Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", PATTERNS)
    medium, medium_meta = pinned_snapshot("Systran/faster-whisper-medium", "08e178d48790749d25932bbc082711ddcfdfbc4f", PATTERNS)
    sanskrit, sa_meta = pinned_snapshot("gnumanth/sushrota-sanskrit-asr-onnx", "d320b7aada7f844b2c78d4f6c935aba77d0327a0", ["preprocessor.onnx", "sushrota_sanskrit_ctc_int8.onnx", "sanskrit_vocab.json"])
    baseline = json.loads((OUT / "automatic-screening.json").read_text())
    report = {"mode": "held_candidate_comparison", "release_approved": False,
              "naturalness_certified": False, "models": {"kala": kala_meta, "small": small_meta,
              "medium": medium_meta, "sanskrit": sa_meta}, "narrations": [], "sanskrit_controls": []}
    # Only held copies are altered; the original recitation is never changed.
    original = OUT / "original-chant.wav"
    expected = baseline["scripture_id"]
    verse = next(v for v in json.loads((ROOT / "data/scripture_catalog.json").read_text())["entries"] if v["id"] == expected)
    reference = "".join(verse["lines"])
    for label, filters in (("original", None), ("reversed_negative", "areverse"), ("silence_negative", "volume=0")):
        path = original
        if filters:
            path = OUT / (label + ".wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(original), "-af", filters, str(path)], check=True, timeout=60)
        tokens = sanskrit_tokens(path, sanskrit)
        hypothesis = "".join(t[0] for t in tokens)
        report["sanskrit_controls"].append({"name": label, "hypothesis": hypothesis,
              "exact_match": normalized(hypothesis) == normalized(reference),
              "character_error_rate": error_rate(reference, hypothesis), "sha256": sha256_file(path)})
    prepared = []
    # The public package auto-downloads model files. Bind its first import and
    # every synthesis call to verified local files; no mutable main lookup.
    def local_download(repo_id, filename=None, **kwargs):
        return pinned_kala_download(kala, repo_id, filename, **kwargs)
    with patch("huggingface_hub.hf_hub_download", side_effect=local_download), \
         patch("huggingface_hub.snapshot_download", side_effect=local_download):
        for name in NAMES:
            script = (OUT / (name + ".txt")).read_text(encoding="utf-8")
            reference = " ".join(p["spoken"] for p in plan_narration(script)["phrases"])
            prepared.append((name, "baseline", OUT / (name + "-raw.wav"), reference, None))
            for speaker in ("kala", "barsha"):
                path = OUT / (name + "-" + speaker + ".wav")
                elapsed = candidate_audio(script, path, speaker)
                prepared.append((name, speaker, path, reference, elapsed))
    for model_name, model_path in (("small", small), ("medium", medium)):
        recognizer = WhisperModel(str(model_path), device="cpu", compute_type="int8",
                                  cpu_threads=4, local_files_only=True)
        for name, voice, path, reference, elapsed in prepared:
            row = transcribe(recognizer, path, reference)
            report["narrations"].append({"name": name, "voice": voice, "recognizer": model_name,
                "seconds": audio_duration(path), "synthesis_seconds": elapsed, "sha256": sha256_file(path), **row})
        del recognizer
    # Never promote candidates based on these ASR-only measurements.
    report["negative_controls_rejected"] = all(not r["exact_match"] for r in report["sanskrit_controls"] if r["name"] != "original")
    (OUT / "held-candidate-comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
