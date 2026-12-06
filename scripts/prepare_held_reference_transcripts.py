"""Private, held-only owner reference transcription and same-text conditioning trial.

No reference text is guessed from the target scripture. ASR hypotheses are not
exact transcripts or evidence of correct pronunciation. Never publishes.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import unicodedata

from scripts.compare_audio_candidates import pinned_snapshot, PATTERNS
from scripts.screen_audio import sanskrit_tokens
from scripts.generate_owner_voice_candidates import checked_reference
from scripts.generate_held_owner_episode import checked_wave, write_wav, sha256
from src.private_voice_host import HeldRuntime, offline_python_connections
from src.private_voice_vault import private_root, new_private_file
from src.chant_gate import audio_duration

REPO = Path(__file__).resolve().parents[1]
SANSKRIT = ("gnumanth/sushrota-sanskrit-asr-onnx", "d320b7aada7f844b2c78d4f6c935aba77d0327a0",
            ["preprocessor.onnx", "sushrota_sanskrit_ctc_int8.onnx", "sanskrit_vocab.json"])
NEPALI = (("DontHash/neptrans-v4-ct2", "4812c55dec961a5eecc40edce55ec7e848644503", PATTERNS),
          ("Systran/faster-whisper-medium", "08e178d48790749d25932bbc082711ddcfdfbc4f", PATTERNS))


def clean_hypothesis(text):
    """Preserve every lexical character, vowel sign, and sacred accent."""
    if not isinstance(text, str):
        raise ValueError("Transcript must be text")
    text = " ".join(unicodedata.normalize("NFC", text).split())
    if not 1 <= len(text) <= 2048 or not any("\u0904" <= c <= "\u0939" for c in text):
        raise ValueError("Missing or invalid Devanagari hypothesis")
    for c in text:
        if unicodedata.category(c)[0] in "LMN" and not (
                "\u0900" <= c <= "\u097f" or "\u1cd0" <= c <= "\u1cff"
                or "\ua8e0" <= c <= "\ua8ff"):
            raise ValueError("Unexpected script in hypothesis")
        if unicodedata.category(c)[0] == "C" and c not in "\u200c\u200d":
            raise ValueError("Unexpected control in hypothesis")
    return text


def select_hypothesis(language, hypotheses):
    expected = 1 if language == "sanskrit" else 2 if language == "nepali" else 0
    if not expected or len(hypotheses) != expected:
        raise ValueError("Missing required recognizer output")
    try:
        texts = [clean_hypothesis(h) for h in hypotheses]
    except ValueError:
        return None
    # Exact NFC/whitespace agreement only; do not collapse Sanskrit vowel
    # lengths, sandhi, signs or punctuation to manufacture an agreement.
    return texts[0] if all(t == texts[0] for t in texts) else None


def recognize(language, reference):
    specs = [SANSKRIT] if language == "sanskrit" else list(NEPALI)
    # Download public pinned ASR assets before handling speech with a model.
    snapshots = [pinned_snapshot(*spec) for spec in specs]
    hypotheses, rows = [], []
    with offline_python_connections():
        for snapshot, metadata in snapshots:
            if language == "sanskrit":
                tokens = sanskrit_tokens(reference, snapshot)
                text = "".join(t[0] for t in tokens)
                evidence = {"token_count": len(tokens), "confidence_calibrated": False}
            else:
                from faster_whisper import WhisperModel
                model = WhisperModel(str(snapshot), device="cpu", compute_type="int8",
                                     cpu_threads=4, local_files_only=True)
                chunks, _ = model.transcribe(str(reference), language="ne", task="transcribe",
                                             temperature=0, beam_size=5,
                                             condition_on_previous_text=False)
                chunks = list(chunks)
                text = " ".join(chunk.text for chunk in chunks)
                scores = [(float(c.avg_logprob), float(c.no_speech_prob)) for c in chunks]
                if not scores or not all(math.isfinite(x) and math.isfinite(y) and
                                         -0.6 <= x <= 0 and 0 <= y <= 0.2 for x, y in scores):
                    # Retain raw hypothesis for diagnosis, but do not condition on it.
                    hypotheses.append("")
                else:
                    hypotheses.append(text)
                evidence = {"segment_count": len(chunks), "provisional_confidence_pass": hypotheses[-1] != ""}
                del model
            if language == "sanskrit":
                hypotheses.append(text)
            rows.append({"model": metadata, "raw_hypothesis": text, **evidence})
    return select_hypothesis(language, hypotheses), rows


def target_text(language):
    if language == "sanskrit":
        entries = json.loads((REPO / "data/scripture_catalog.json").read_text())["entries"]
        verse = next(v for v in entries if v["id"] == "bhagavad_gita_2_64")
        if verse["kind"] != "shloka" or verse["verification_status"] != "verified":
            raise ValueError("Require verified classical shloka, not Vedic chant")
        return verse["sanskrit"], 512
    narration = json.loads((REPO / "data/gita_2_64_premium_narration.json").read_text())
    return " ".join(narration[k] for k in ("context", "meaning", "reflection")), 1024


def comparison(runtime, reference, hypothesis, language, output):
    import torch
    text, tokens = target_text(language)
    for label, transcript in (("embedding-only", None), ("tentative-transcript", hypothesis)):
        settings = {"ref_audio": str(reference), "x_vector_only_mode": transcript is None}
        if transcript is not None:
            settings["ref_text"] = transcript
        with offline_python_connections(), torch.inference_mode():
            prompt = runtime.model.create_voice_clone_prompt(**settings)
            torch.manual_seed(314)
            wavs, rate = runtime.model.generate_voice_clone(
                text=text, language=language, voice_clone_prompt=prompt,
                max_new_tokens=tokens, do_sample=False)
        if len(wavs) != 1:
            raise ValueError("Expected one waveform; no fallback")
        wave = checked_wave(wavs[0], rate, 60)
        wav = output / (label + ".wav")
        write_wav(wav, wave)
        mp3 = wav.with_suffix(".mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(wav), "-codec:a",
                        "libmp3lame", "-b:a", "192k", str(mp3)], check=True, timeout=60)
        mp3.chmod(0o600)
        yield {"mode": label, "duration_seconds": audio_duration(mp3),
               "sha256": sha256(mp3), "spoken_coverage_validated": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--model-root", type=Path, help="Required only for the optional held comparison")
    parser.add_argument("--language", required=True, choices=("sanskrit", "nepali"))
    args = parser.parse_args()
    os.umask(0o077)
    root = private_root(args.root)
    qualification = json.loads((REPO / "data/voice_model_qualification.json").read_text())
    reference = checked_reference(root, args.language, qualification)
    digest = sha256(reference)
    output = root / "held-output" / (args.language + "-reference-transcript-v1")
    output.mkdir(mode=0o700, exist_ok=False)
    hypothesis, evidence = recognize(args.language, reference)
    if sha256(reference) != digest:
        raise ValueError("Owner reference changed during recognition")
    report = {"status": "HELD", "language": args.language, "reference_sha256": digest,
              "candidate": hypothesis, "recognition_evidence": evidence,
              "exact_reference_transcript_validated": False, "speaker_identity_validated": False,
              "pronunciation_validated": False, "release_approved": False,
              "publishing_enabled": False}
    new_private_file(output / "reference-asr.json",
                     json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8"))
    if args.model_root is not None and hypothesis is not None:
        runtime = HeldRuntime(args.model_root, qualification)
        runtime.load()
        if sha256(reference) != digest:
            raise ValueError("Owner reference changed before conditioning")
        new_private_file(output / "target.txt", target_text(args.language)[0].encode("utf-8"))
        rows = []
        for row in comparison(runtime, reference, hypothesis, args.language, output):
            rows.append(row)
        new_private_file(output / "comparison.json", json.dumps({
            "status": "HELD", "rows": rows, "release_approved": False,
            "exact_reference_transcript_validated": False,
            "pronunciation_validated": False, "publishing_enabled": False
        }, indent=2).encode())
    print(json.dumps({"status": "HELD", "language": args.language,
                      "candidate_available": hypothesis is not None,
                      "release_approved": False}))


if __name__ == "__main__":
    main()
