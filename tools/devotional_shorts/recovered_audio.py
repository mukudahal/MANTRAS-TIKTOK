"""Recover the exact already-rendered V4 review audio; never approve publication."""
import json
import math
import re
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
        "V4.srt": lock["sha256"]["approved.srt"],
        "V4-soundtrack.wav": MASTER_SHA256,
    }
    sources = {name: assets / name for name in files}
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
    targets = {"V4-soundtrack.wav": soundtrack, "V4.srt": sources["V4.srt"],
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


def review_ass(srt, output, duration):
    """Rebuild review-only dialogue captions from the exact locked SRT."""
    from PIL import ImageFont, features
    if not features.check("raqm"):
        raise ValueError("Devanagari shaping requires RAQM")
    font_path = subprocess.check_output(
        ["fc-match","-f","%{file}","Noto Sans Devanagari:style=Bold"],text=True).strip()
    font = ImageFont.truetype(font_path,72)
    pattern = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})")
    def ms(stamp):
        m = pattern.fullmatch(stamp)
        if not m:
            raise ValueError("Malformed caption time")
        h,mn,sec,milli = map(int,m.groups())
        if mn >= 60 or sec >= 60:
            raise ValueError("Malformed caption time")
        return ((h*60+mn)*60+sec)*1000+milli
    def stamp(value):
        n = round(value/10)
        return f"{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}"
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Noto Sans Devanagari,72,&H00E9F5FF,&H00FFFFFF,&H00110B14,&H50070609,-1,0,0,0,100,100,0,0,1,4.3,3.3,2,72,72,490,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    rows=[]; prev=0
    for idx,block in enumerate(re.split(r"\n\s*\n",Path(srt).read_text(encoding="utf-8").strip()),1):
        parts=block.splitlines()
        if len(parts)<3 or parts[0].strip()!=str(idx):
            raise ValueError("Malformed caption sequence")
        times=parts[1].split(" --> ")
        if len(times)!=2:
            raise ValueError("Malformed caption interval")
        a,b=map(ms,times)
        if a<prev or b<=a or b>duration*1000:
            raise ValueError("Caption interval outside locked timeline")
        prev=b
        body=" ".join(parts[2:]).strip()
        if not body or any(c in body for c in "{}\\"):
            raise ValueError("Unsafe or empty caption")
        lines=[""]
        for word in body.split():
            line=(lines[-1]+" "+word).strip()
            if font.getlength(line)<=930:
                lines[-1]=line
            elif not lines[-1] or font.getlength(word)>930:
                raise ValueError("Caption word exceeds safe area")
            else:
                lines.append(word)
        if len(lines)>2:
            raise ValueError("Caption exceeds two safe lines")
        body=r"\N".join(lines)
        rows.append(f"Dialogue: 0,{stamp(a)},{stamp(b)},Main,,0,0,0,,{{\\an2\\pos(540,1430)}}{body}")
    if not rows:
        raise ValueError("Missing dialogue captions")
    Path(output).write_text(header+"\n".join(rows)+"\n",encoding="utf-8")
