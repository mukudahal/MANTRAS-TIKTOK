"""Recover the exact already-rendered V4 review audio; never approve publication."""
import json
import math
from pathlib import Path
import shutil
import subprocess
from audio_v4 import checksum, measure

# Verified against the owner's private Library artifacts on December 10.
MASTER_SHA256 = "ce23fc08e22febc5cdd0c0b6c99ca5dfd7b378c610881f9c35bb3a5a4a61fa67"
EXPECTED_DURATION = 68

def recover(assets, out, lock):
    assets, out = Path(assets), Path(out)
    if lock["duration"] != EXPECTED_DURATION:
        raise ValueError("Recovered master is specific to Gita 12.9")
    files = {
        "Gita-12-9-Original-Narration.wav": lock["sha256"]["Narration.wav"],
        "V4-srt": lock["sha256"]["approved.srt"],
        "V4-soundtrack.wav": MASTER_SHA256,
    }
    sources = {name: assets / ("V4.srt" if name == "V4-srt" else name) for name in files}
    for name, expected in files.items():
        src = sources[name]
        if not src.is_file() or src.is_symlink() or checksum(src) != expected:
            raise ValueError(f"Missing or changed recovered review input: {name}")
    soundtrack = sources["V4-soundtrack.wav"]
    streams = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,codec_type,sample_rate,channels,duration_ts,time_base",
        "-of", "json", str(soundtrack)], text=True))["streams"]
    if len(streams) != 1:
        raise ValueError("Expected one audio-only stream")
    row = streams[0]
    if (row["codec_type"], row["codec_name"], row["sample_rate"],
        row["channels"], row["time_base"], int(row["duration_ts"])) != (
        "audio", "pcm_s24le", "48000", 2, "1/48000", EXPECTED_DURATION*48000):
        raise ValueError("Recovered master violates PCM and duration contract")
    values = measure(soundtrack)
    loudness, peak = float(values["input_i"]), float(values["input_tp"])
    if not (math.isfinite(loudness) and math.isfinite(peak) and
            -16 <= loudness <= -14 and peak <= -1):
        raise ValueError("Recovered master outside loudness limits")
    out.mkdir(parents=True, exist_ok=True)
    targets = {"V4-soundtrack.wav": soundtrack, "V4.srt": sources["V4-srt"],
               "Narration.wav": sources["Gita-12-9-Original-Narration.wav"]}
    if any((out / name).exists() for name in targets):
        raise ValueError("Use a fresh review output directory")
    for name, src in targets.items():
        with src.open("rb") as a, (out / name).open("xb") as b:
            shutil.copyfileobj(a,b)
        if checksum(out / name) != checksum(src):
            raise ValueError("Recovered audio copy changed")
    return {"duration":EXPECTED_DURATION, "master_lufs":loudness, "master_dbtp":peak,
            "narration_checksum":files["Gita-12-9-Original-Narration.wav"],
            "soundtrack_checksum":MASTER_SHA256, "review_only":True,
            "publication_approved":False}
