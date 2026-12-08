"""9:16 FFmpeg renderer: human chanting first, Sagar's Nepali explanation second.
Video duration is derived from source audio; no hard-coded one-minute ceiling.
Requires specifically licensed media and fonts with Devanagari shaping.
"""
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import Config, ROOT
from .media import media_for_mantra
from .voice import speak_nepali

def run(*args):
    cmd = [str(arg) for arg in args]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(f"Command failed: {' '.join(cmd[:8])}\n{result.stderr[-3000:]}")
    return result.stdout

def probe(path):
    return json.loads(run("ffprobe", "-v", "error", "-show_format", "-show_streams",
                          "-of", "json", path))

def duration(path):
    result = probe(path)
    return float(result["format"]["duration"])

def get_font():
    choices = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Regular.ttf",
    ]
    for choice in choices:
        if Path(choice).exists():
            return choice
    raise RuntimeError("Devanagari Noto font missing: install fonts-noto-core")

def split_pages(text, font, max_width=860, max_lines=5):
    """Pages preserve the original text without abbreviating any scripture."""
    words = text.split()
    if not words:
        raise ValueError("Cannot render empty text")
    pages, lines, line = [], [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if font.getlength(candidate) <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
            if len(lines) >= max_lines:
                pages.append("\n".join(lines))
                lines = []
    if line:
        lines.append(line)
    if lines:
        pages.append("\n".join(lines))
    return pages

def frame(background: Path, title: str, source: str, body: str, path: Path, cfg: Config):
    fontfile = get_font()
    img = ImageOps.fit(Image.open(background).convert("RGB"), (cfg.width, cfg.height))
    base = img.convert("RGBA")
    tint = Image.new("RGBA", base.size, (3, 9, 23, 0))
    td = ImageDraw.Draw(tint)
    td.rectangle((0, 0, cfg.width, cfg.height), fill=(4, 12, 28, 95))
    td.rounded_rectangle((62, 545, cfg.width - 62, 1460), radius=36, fill=(5, 10, 27, 212))
    base = Image.alpha_composite(base, tint)
    draw = ImageDraw.Draw(base)
    heading_font = ImageFont.truetype(fontfile, 56)
    src_font = ImageFont.truetype(fontfile, 37)
    body_font = ImageFont.truetype(fontfile, 66)
    footer_font = ImageFont.truetype(fontfile, 32)
    draw.text((cfg.width // 2, 310), "ॐ", font=ImageFont.truetype(fontfile, 116),
              fill="#FFDB8B", anchor="mm")
    draw.text((cfg.width // 2, 625), title, font=heading_font, fill="#F6D68B", anchor="mm")
    draw.text((cfg.width // 2, 725), source, font=src_font, fill="#E2E9F4", anchor="mm")
    lines = body.splitlines()
    line_height = 116
    y = 1020 - (len(lines) - 1) * line_height / 2
    for line in lines:
        draw.text((cfg.width // 2, int(y)), line, font=body_font,
                  fill="#FFFFFF", anchor="mm", stroke_width=1, stroke_fill="#152031")
        y += line_height
    draw.text((cfg.width // 2, 1760), "MANTRAS • TIKTOK", font=footer_font,
              fill="#F6D68B", anchor="mm")
    base.convert("RGB").save(path, quality=94)

def concat_voice(chant: Path, narration: Path, dest: Path) -> float:
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", chant, "-i", narration, "-filter_complex",
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=pad_dur=0.8[a];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[b];"
        "[a][b]concat=n=2:v=0:a=1,alimiter=limit=0.95[out]",
        "-map", "[out]", "-c:a", "pcm_s16le", dest)
    return duration(dest)

def mix_music(voice: Path, music: Path | None, dest: Path) -> None:
    if music is None:
        shutil.copyfile(voice, dest)
        return
    d = duration(voice)
    fade_start = max(0.0, d - 1.4)
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", voice, "-stream_loop", "-1", "-i", music,
        "-filter_complex",
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][vside];"
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.13,"
        f"afade=t=in:st=0:d=1,afade=t=out:st={fade_start:.3f}:d=1.4[bed];"
        "[bed][vside]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=450[duck];"
        "[voice][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]",
        "-map", "[out]", "-c:a", "pcm_s16le", dest)

def make_clip(still: Path, seconds: float, dest: Path, cfg: Config):
    # Very slow camera zoom (photographic Ken Burns motion; not synthetic real footage).
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1",
        "-framerate", str(cfg.fps), "-i", still, "-t", f"{seconds:.3f}",
        "-vf",
        f"zoompan=z='min(zoom+0.00003,1.06)':d=1:s={cfg.width}x{cfg.height}:fps={cfg.fps},"
        "format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-r", str(cfg.fps), "-movflags", "+faststart", dest)

def render(mantra: dict, out: Path, cfg: Config = Config()):
    """Creates video + metadata without uploading or automatically publishing."""
    from .production_style import reject_legacy
    reject_legacy("legacy still-image preview")
    chant, bg, music = media_for_mantra(mantra)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mantra_") as tmp:
        t = Path(tmp)
        narration = speak_nepali(mantra["nepali_explanation"], t / "nepali.mp3", cfg)
        chant_time = duration(chant) + 0.8
        voice_time = duration(narration)
        full_voice = t / "voice.wav"
        full_duration = concat_voice(chant, narration, full_voice)
        mixed = t / "mixed.wav"
        mix_music(full_voice, music, mixed)
        font = ImageFont.truetype(get_font(), 66)
        specs = [
            ("संस्कृत मन्त्र", mantra["sanskrit"], chant_time),
            ("नेपाली अर्थ", mantra["nepali_explanation"], voice_time),
        ]
        clips = []
        index = 0
        for title, words, section_duration in specs:
            pages = split_pages(words, font)
            weights = [max(1, len(page.replace("\n", ""))) for page in pages]
            total_weight = sum(weights)
            remaining = section_duration
            for page_no, (page, weight) in enumerate(zip(pages, weights)):
                seconds = (section_duration * weight / total_weight
                           if page_no < len(pages) - 1 else remaining)
                remaining -= seconds
                if seconds <= 0:
                    raise ValueError("Invalid audio page duration")
                still = t / f"still_{index:03d}.jpg"
                frame(bg, title, f'{mantra["source"]} • {mantra["reference"]}', page, still, cfg)
                clip = t / f"clip_{index:03d}.mp4"
                make_clip(still, seconds, clip, cfg)
                clips.append(clip)
                index += 1
        playlist = t / "concat.txt"
        playlist.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips))
        pictures = t / "pictures.mp4"
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", playlist,
            "-c:v", "copy", "-an", pictures)
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", pictures, "-i", mixed, "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{full_duration:.3f}", "-movflags", "+faststart", out)
        info = {"mantra_id": mantra["id"], "source": mantra["source"],
                "reference": mantra["reference"], "duration": duration(out),
                "speech_duration": full_duration, "resolution": [cfg.width, cfg.height],
                "music": bool(music), "published": False}
        out.with_suffix(".json").write_text(json.dumps(info, ensure_ascii=False, indent=2))
        return info
