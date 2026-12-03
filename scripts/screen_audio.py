"""Run real offline ASR against held benchmark audio, without reference prompts."""
import json
import subprocess
from pathlib import Path

from src.automated_audio_qa import screening_report, narration_result
from src.chant_gate import audio_duration, sha256_file
from src.narration_plan import plan_narration

ROOT = Path(__file__).resolve().parents[1]


def snapshot(repo, patterns):
    from huggingface_hub import HfApi, snapshot_download
    revision = HfApi().model_info(repo).sha
    path = Path(snapshot_download(repo, revision=revision, allow_patterns=patterns))
    return path, {"repository": repo, "revision": revision,
                  "files": {p.name: sha256_file(p) for p in path.iterdir() if p.is_file()}}


def sanskrit_tokens(path, model):
    import numpy as np
    import onnxruntime as ort
    audio = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                     "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                    timeout=60)
    wav = np.frombuffer(audio, dtype="<f4")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    prep = ort.InferenceSession(str(model / "preprocessor.onnx"), sess_options=opts,
                                providers=["CPUExecutionProvider"])
    asr = ort.InferenceSession(str(model / "sushrota_sanskrit_ctc_int8.onnx"), sess_options=opts,
                               providers=["CPUExecutionProvider"])
    vocab = json.loads((model / "sanskrit_vocab.json").read_text(encoding="utf-8"))
    features, flen = prep.run(None, {"audio_signal": wav[None, :],
                                     "length": np.array([len(wav)], dtype=np.int64)})
    logits = asr.run(None, {"audio_signal": features, "length": flen})[0]
    ids = np.argmax(logits[0], axis=-1)
    # Approximate acoustic frame boundaries, not certified phoneme timings.
    step = len(wav) / 16000 / len(ids)
    tokens = []
    i = 0
    while i < len(ids):
        j = i + 1
        while j < len(ids) and ids[j] == ids[i]:
            j += 1
        token = int(ids[i])
        if token != 0:
            piece = vocab[token] if isinstance(vocab, list) else vocab[str(token)]
            tokens.append((piece.replace("▁", " "), i * step, j * step))
        i = j
    return tokens


def main():
    from faster_whisper import WhisperModel
    out = ROOT / "output/held-audio-benchmark"
    source = json.loads((out / "report.json").read_text(encoding="utf-8"))["chant_source"]
    verse = next(v for v in json.loads((ROOT / "data/scripture_catalog.json").read_text(encoding="utf-8"))["entries"] if v["id"] == source["scripture_id"])
    sa, sa_meta = snapshot("gnumanth/sushrota-sanskrit-asr-onnx", ["preprocessor.onnx", "sushrota_sanskrit_ctc_int8.onnx", "sanskrit_vocab.json"])
    ne, ne_meta = snapshot("Systran/faster-whisper-small", ["config.json", "model.bin", "tokenizer.json", "vocabulary.*", "preprocessor_config.json"])
    recognizer = WhisperModel(str(ne), device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    original = out / "original-chant.wav"
    tokens = sanskrit_tokens(original, sa)
    narrations = []
    for name in ("gita-2-64-nepali", "gita-2-64-reflection", "nachiketa-1", "nachiketa-2"):
        path = out / (name + "-raw.wav")
        script = (out / (name + ".txt")).read_text(encoding="utf-8")
        expected = " ".join(p["spoken"] for p in plan_narration(script)["phrases"])
        segments, _ = recognizer.transcribe(str(path), language="ne", task="transcribe", temperature=0,
                                              beam_size=5, condition_on_previous_text=False)
        segments = list(segments)
        hypothesis = " ".join(s.text for s in segments)
        row = narration_result(expected, hypothesis, [s.avg_logprob for s in segments],
                               [s.no_speech_prob for s in segments])
        narrations.append({"name": name, "audio_sha256": sha256_file(path),
                           "expected": expected, "hypothesis": hypothesis, **row})
    report = screening_report(original, source, verse, tokens, audio_duration(original), narrations)
    report.update({"models": {"sanskrit": sa_meta, "nepali": ne_meta},
                   "sanskrit_transcript": "".join(t[0] for t in tokens),
                   "timings": "approximate CTC acoustic frame timestamps",
                   "production_policy": "skip failed/uncertain recordings; never fabricate approval"})
    (out / "automatic-screening.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
