"""Held-only Nepali ASR calibration using real human speech controls."""
import csv
import json
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from src.automated_audio_qa import error_rate, normalized
from src.chant_gate import sha256_file
from src.narration_plan import plan_narration
from scripts.compare_audio_candidates import NAMES, OUT, PATTERNS, pinned_snapshot, transcribe

FLEURS = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
NEPTRANS = "4812c55dec961a5eecc40edce55ec7e848644503"
ROOT = "data/ne_np"
CONTROL_COUNT = 8


def human_controls(directory):
    from huggingface_hub import hf_hub_download
    files = {}
    for relative in ("test.tsv", "audio/test.tar.gz"):
        files[relative] = Path(hf_hub_download("google/fleurs", f"{ROOT}/{relative}",
                                   repo_type="dataset", revision=FLEURS))
    selected = {}
    seen = set()
    with files["test.tsv"].open(encoding="utf-8", newline="") as table:
        for row in csv.reader(table, delimiter="\t"):
            if len(row) < 4:
                continue
            name, reference = Path(row[1]).name, row[3].strip()
            clean = normalized(reference)
            if not name.endswith(".wav") or len(clean) < 25 or clean in seen:
                continue
            if any(not "\u0900" <= c <= "\u097f" for c in clean):
                continue
            selected[name] = reference
            seen.add(clean)
            if len(selected) == CONTROL_COUNT:
                break
    if len(selected) != CONTROL_COUNT:
        raise RuntimeError("Insufficient distinct Nepali reference controls")
    controls = []
    with tarfile.open(files["audio/test.tar.gz"], "r:gz") as archive:
        for member in archive:
            name = Path(member.name).name
            if name not in selected or not member.isfile():
                continue
            if not 0 < member.size <= 8 * 1024 * 1024:
                raise RuntimeError("Unexpected control clip size")
            stream = archive.extractfile(member)
            if stream is None:
                raise RuntimeError("Missing clip bytes")
            path = directory / name
            with stream:
                path.write_bytes(stream.read())
            controls.append((name, path, selected.pop(name)))
            if not selected:
                break
    if selected:
        raise RuntimeError("Control audio missing from pinned test archive")
    controls.sort(key=lambda row: row[0])
    return controls, {"dataset": "google/fleurs", "revision": FLEURS,
                      "split": "ne_np/test", "license": "CC BY 4.0",
                      "attribution": "Google FLEURS",
                      "files": {name: sha256_file(path) for name, path in files.items()}}


def main():
    from faster_whisper import WhisperModel
    model_specs = [
        ("small", "Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120"),
        ("medium", "Systran/faster-whisper-medium", "08e178d48790749d25932bbc082711ddcfdfbc4f"),
        ("neptrans", "DontHash/neptrans-v4-ct2", NEPTRANS),
    ]
    report = {"mode": "held_nepali_asr_calibration", "release_approved": False,
              "naturalness_certified": False, "models": {}, "controls": [], "narrations": []}
    with TemporaryDirectory() as tmp:
        controls, report["dataset"] = human_controls(Path(tmp))
        for label, repo, revision in model_specs:
            model, meta = pinned_snapshot(repo, revision, PATTERNS)
            report["models"][label] = meta
            asr = WhisperModel(str(model), device="cpu", compute_type="int8",
                               cpu_threads=4, local_files_only=True)
            for i, (name, path, reference) in enumerate(controls):
                result = transcribe(asr, path, reference)
                wrong = controls[(i+1) % len(controls)][2]
                report["controls"].append({"recognizer": label, "name": name,
                    "sha256": sha256_file(path), "reference": reference, **result,
                    "wrong_reference_error_rate": error_rate(wrong, result["hypothesis"])})
            if label == "neptrans":
                for name in NAMES:
                    script = (OUT / (name + ".txt")).read_text(encoding="utf-8")
                    reference = " ".join(p["spoken"] for p in plan_narration(script)["phrases"])
                    for voice, suffix in (("baseline", "-raw.wav"), ("kala", "-kala.wav"), ("barsha", "-barsha.wav")):
                        path = OUT / (name + suffix)
                        report["narrations"].append({"recognizer": label, "name": name, "voice": voice,
                            "sha256": sha256_file(path), **transcribe(asr, path, reference)})
            del asr
    for label, _, _ in model_specs:
        subset = [r for r in report["controls"] if r["recognizer"] == label]
        if len(subset) != CONTROL_COUNT:
            raise RuntimeError("Incomplete human control calibration")
        report["models"][label]["human_mean_cer"] = sum(r["character_error_rate"] for r in subset) / len(subset)
        report["models"][label]["wrong_reference_mean_cer"] = sum(r["wrong_reference_error_rate"] for r in subset) / len(subset)
        report["models"][label]["all_human_controls_pass"] = all(r["screen_pass"] for r in subset)
    # This is a small, out-of-domain diagnostic, not certification.
    (OUT / "held-nepali-asr-calibration.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
