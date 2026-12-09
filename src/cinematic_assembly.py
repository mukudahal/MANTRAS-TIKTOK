"""Assemble a complete genuine-motion render and soundtrack; never publish.

Requires external assets and a real reviewed animation. Technical media
checks cannot establish whether imagery is culturally correct or animated.
"""
import argparse
import hashlib
import json
import os
from fractions import Fraction
from pathlib import Path
import subprocess
import tempfile


def probe(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        timeout=60))


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_inputs(visual, audio, slot):
    if slot not in ("morning", "evening"):
        raise ValueError("Unknown publication slot")
    v, a = probe(visual), probe(audio)
    vs, aus = v["streams"], a["streams"]
    if len(vs) != 1 or vs[0]["codec_type"] != "video":
        raise ValueError("Silent animation source must have one video stream only")
    if len(aus) != 1 or aus[0]["codec_type"] != "audio":
        raise ValueError("Soundtrack must have exactly one audio stream")
    s = vs[0]
    if (s["width"], s["height"]) != (2160, 3840) or Fraction(s["avg_frame_rate"]) != 30 or Fraction(s["r_frame_rate"]) != 30:
        raise ValueError("Animation must be native 2160x3840 at 30 fps")
    vd, ad = float(v["format"]["duration"]), float(a["format"]["duration"])
    lo, hi = (30, 60) if slot == "morning" else (60, 180)
    if not lo <= ad <= hi or not lo <= vd <= hi:
        raise ValueError("Duration outside slot limit")
    if abs(vd-ad) > 1/30 + .001:
        raise ValueError("Animation must match narration within one frame; no truncation")
    return ad


def assemble(visual, audio, output, slot):
    visual, audio, output = map(Path, (visual, audio, output))
    report = output.with_suffix(".json")
    if output.suffix.lower() != ".mp4" or output.exists() or output.is_symlink() or report.exists() or report.is_symlink():
        raise ValueError("New MP4 and report paths required")
    duration = validate_inputs(visual, audio, slot)
    hashes = {"visual_sha256": sha(visual), "audio_sha256": sha(audio)}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder) / "result.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(visual), "-i", str(audio),
                        "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1",
                        "-map_chapters", "-1", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(temp)],
                       check=True, timeout=1800)
        m = probe(temp)
        streams = m["streams"]
        if (len(streams) != 2 or streams[0]["codec_name"] != "h264" or streams[1]["codec_name"] != "aac"
                or (streams[0]["width"], streams[0]["height"]) != (2160, 3840)
                or Fraction(streams[0]["avg_frame_rate"]) != 30
                or abs(float(m["format"]["duration"])-duration) > .1):
            raise ValueError("Final media check failed")
        if hashes != {"visual_sha256": sha(visual), "audio_sha256": sha(audio)}:
            raise ValueError("Inputs changed during assembly")
        result = {"status": "HELD", **hashes, "output_sha256": sha(temp),
                  "duration_seconds": float(m["format"]["duration"]),
                  "width": 2160, "height": 3840, "fps": 30,
                  "subtitle_streams": 0, "burned_in_text_reviewed": False,
                  "actual_character_motion_reviewed": False,
                  "scripture_and_voice_reviewed": False, "release_approved": False,
                  "publishing_enabled": False}
        # Atomic no-overwrite link into the same filesystem.
        os.link(temp, output)
        with report.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--visual", type=Path, required=True)
    p.add_argument("--audio", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--slot", choices=("morning", "evening"), required=True)
    args = p.parse_args()
    os.umask(0o077)
    print(json.dumps(assemble(args.visual, args.audio, args.output, args.slot)))


if __name__ == "__main__":
    main()
