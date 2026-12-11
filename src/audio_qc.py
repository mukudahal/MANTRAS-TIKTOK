"""Technical decoded-audio QC. Does not certify pronunciation or rights."""
import argparse
import json
import math
import re
import subprocess
import numpy as np


def check(path, expected, tolerance=.12):
    if not math.isfinite(expected) or expected <= 0:
        raise ValueError("Expected positive script duration")
    raw = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                                  "-i", str(path), "-map", "0:a:0", "-ac", "1",
                                  "-ar", "48000", "-f", "f32le", "-"], timeout=300)
    x = np.frombuffer(raw, dtype="<f4")
    seconds = len(x) / 48000
    if not len(x) or not np.isfinite(x).all() or abs(seconds-expected) > tolerance:
        raise ValueError("Missing audio or duration mismatch")
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x*x)))
    if rms < .003 or peak < .01:
        raise ValueError("Silent or inaudible audio")
    if peak >= .999:
        raise ValueError("Clipped audio")
    # Avoid accepting mostly silent streams or long unplanned silent passages.
    windows = [x[i:i+4800] for i in range(0, len(x), 4800)]
    active = [float(np.sqrt(np.mean(w*w))) >= .003 for w in windows]
    longest = run = 0
    for a in active:
        run = 0 if a else run + 1
        longest = max(longest, run)
    if sum(active)/len(active) < .45 or longest > 20:
        raise ValueError("Excess silence in narration")
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path),
                             "-map", "0:a:0", "-af", "ebur128=peak=true",
                             "-f", "null", "-"], capture_output=True, text=True,
                            check=True, timeout=300)
    tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", result.stderr)
    if not tp or float(tp[-1]) >= -1:
        raise ValueError("Missing or clipping true peak evidence")
    return {"seconds": seconds, "rms": rms, "peak": peak, "true_peak_db": float(tp[-1]),
            "active_fraction": sum(active)/len(active), "longest_silence_seconds": longest / 10}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--duration", required=True, type=float)
    a = p.parse_args()
    print(json.dumps(check(a.path, a.duration)))
