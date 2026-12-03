"""Prepare private pause-bounded owner references; never approve a master voice."""
import hashlib
import argparse
import json
from pathlib import Path
import subprocess

from .private_voice_vault import private_root, new_private_file


def select_reference(waveform, rate):
    """Choose 6–15 seconds between quiet regions, without retiming the speaker."""
    import numpy as np
    waveform = np.asarray(waveform, dtype=np.float32)
    if waveform.ndim != 1 or not np.isfinite(waveform).all() or rate != 24000:
        raise ValueError("Finite mono 24 kHz audio required")
    if len(waveform) < 6 * rate or np.max(np.abs(waveform)) < 0.005:
        raise ValueError("Insufficient audible owner reference")
    hop = rate // 50
    inspected = waveform[:45 * rate]
    frames = inspected[:len(inspected) // hop * hop].reshape(-1, hop)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    quiet = rms < max(0.003, float(rms.max()) * 0.08)
    boundaries = []
    i = 0
    while i < len(quiet):
        end = i + 1
        while end < len(quiet) and quiet[end] == quiet[i]:
            end += 1
        if quiet[i] and end - i >= 8:
            boundaries.append((i + end) // 2)
        i = end
    candidates = []
    for start in boundaries:
        for end in boundaries:
            seconds = (end - start) / 50
            if 6 <= seconds <= 15 and float(np.mean(~quiet[start:end])) >= 0.6:
                candidates.append((abs(seconds - 12), start, end))
    if not candidates:
        raise ValueError("No adequate pause-bounded reference; do not cut mid-word")
    _, start, end = min(candidates)
    clip = waveform[start * hop:end * hop].copy()
    peak = float(np.max(np.abs(clip)))
    if float(np.mean(np.abs(clip) >= 0.999)) > 0.001:
        raise ValueError("Reference clipping requires separate repair")
    gain = min(10 ** (-3 / 20) / peak, 4.0)
    return clip * gain, {"start_seconds": start / 50, "end_seconds": end / 50,
                         "duration_seconds": len(clip) / rate,
                         "gain_db": float(20 * np.log10(gain)),
                         "processing": "mono 24kHz, pause boundaries, bounded gain only; no retiming"}


def prepare(root, language, original, qualification):
    from .owner_voice_policy import require_owner_clone_enabled
    require_owner_clone_enabled()
    import numpy as np
    import soundfile as sf
    if language not in {"sanskrit", "nepali"}:
        raise ValueError("Explicit owner language required")
    root = private_root(root)
    original = Path(original)
    if original.is_symlink() or not original.is_file() or original.stat().st_mode & 0o077:
        raise ValueError("Private original owner recording required")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(original), "-ac", "1",
                          "-ar", "24000", "-f", "f32le", "-"],
                         capture_output=True, check=True, timeout=60).stdout
    clip, measurements = select_reference(np.frombuffer(raw, dtype="<f4"), 24000)
    output = root / "references" / (language + "-candidate.wav")
    with output.open("xb") as stream:
        output.chmod(0o600)
        sf.write(stream, clip, 24000, format="WAV", subtype="PCM_16")
    profile = {"profile_id": "MANTRAS_" + language.upper() + "_MASTER",
               "language": language, "version": 1, "status": "candidate_not_activated",
               "source_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
               "reference_file": output.name,
               "reference_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
               "measurements": measurements,
               "model_repository": qualification["model_repository"],
               "model_revision": qualification["volt"]["revision"],
               "conditioning": "owner_reference_embedding_only",
               "exact_reference_transcript": None,
               "transcript_validated": False, "owner_identity_validated": False,
               "pronunciation_validated": False, "release_approved": False}
    new_private_file(root / "profiles" / (profile["profile_id"] + ".json"),
                     json.dumps(profile, ensure_ascii=False, indent=2).encode())
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--language", choices=("sanskrit", "nepali"), required=True)
    args = parser.parse_args()
    qualification = json.loads((Path(__file__).resolve().parents[1] / "data/voice_model_qualification.json").read_text())
    profile = prepare(args.root, args.language, args.original, qualification)
    print(json.dumps({"language": args.language, "status": profile["status"],
                      "duration_seconds": profile["measurements"]["duration_seconds"],
                      "release_approved": False}))


if __name__ == "__main__":
    main()
