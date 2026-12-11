"""Technical MP4 validation; does not certify editorial or artistic quality."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess


def inspect(path, profile, duration=None):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Missing regular nonempty MP4")
    data = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
         "-of", "json", str(path)], timeout=600))
    streams = data["streams"]
    video = [s for s in streams if s["codec_type"] == "video"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    if len(streams) != 2 or len(video) != 1 or len(audio) != 1:
        raise ValueError("Exactly one video and one audio stream required")
    v, a = video[0], audio[0]
    sizes = {"smoke": (1080, 1920), "pilot_morning": (1080, 1920), "morning": (2160, 3840), "evening": (2160, 3840)}
    if ((v["width"], v["height"]) != sizes[profile]
            or v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p"
            or any(Fraction(v[k]) != 30 for k in ("avg_frame_rate", "r_frame_rate"))
            or a["codec_name"] != "aac" or a.get("sample_rate") != "48000"):
        raise ValueError("Incorrect locked media format")
    vd, ad = (float(s["duration"]) for s in (v, a))
    fd = float(data["format"]["duration"])
    if not all(math.isfinite(d) and d > 0 for d in (vd, ad, fd)):
        raise ValueError("Invalid stream duration")
    frames = int(v.get("nb_read_frames", 0))
    if abs(frames / 30 - vd) > .034 or abs(vd - ad) > .1 or abs(vd - fd) > .1:
        raise ValueError("Frame count or stream duration mismatch")
    low, high = {"smoke": (5, 5), "pilot_morning": (30, 60), "morning": (30, 60), "evening": (60, 180)}[profile]
    if not low - .034 <= vd <= high + .034 or (duration is not None and abs(vd-duration) > .034):
        raise ValueError("Duration outside requested profile")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                    "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
                   check=True, timeout=600)
    return {"profile": profile, "width": v["width"], "height": v["height"],
            "frames": frames, "duration": vd, "audio_duration": ad, "decode_passed": True}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--profile", choices=("smoke", "pilot_morning", "morning", "evening"), required=True)
    p.add_argument("--duration", type=float)
    args = p.parse_args()
    print(json.dumps(inspect(args.path, args.profile, args.duration)))
