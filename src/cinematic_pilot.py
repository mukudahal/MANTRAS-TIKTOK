"""A visual-first, nonpublishing TikTok-quality sample with real licensed Himalayan photos.

The sample intentionally NEVER calls TikTok. Human Sanskrit chanting is preferred;
a neural Sanskrit reading is used only when properly licensed chanting is unavailable.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps
import edge_tts
from .voice import speak_nepali

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples" / "Gayatri_Cinematic_TikTok_Sample.mp4"
CHANT_ASSET = ROOT / "assets" / "chanting" / "gayatri_mantra.ogg"
REQUIRE_HUMAN_CHANT = True
W, H, FPS, SR = 1080, 1920, 30, 48000

# Actual photographs published under the Unsplash License (attribution in README).
PHOTOS = [
    ("https://images.unsplash.com/photo-1697012511698-f3e99c2cdb0d?fm=jpg&w=1250&q=85",
     "Embla Voss", "https://unsplash.com/photos/OSnGmbS0I-c"),
    ("https://images.unsplash.com/photo-1615752592676-f6bd84f9419d?fm=jpg&w=1250&q=85",
     "Raimond Klavins", "https://unsplash.com/photos/-Ga2RXHz_pI"),
    ("https://images.unsplash.com/photo-1660914167684-5a0e9ba7c4a6?fm=jpg&w=1250&q=85",
     "ashok acharya", "https://unsplash.com/photos/lS6OFwqFqTQ"),
]
CURRENT_MANTRA = {
    "title": "गायत्री मन्त्र",
    "reference": "ऋग्वेद ३.६२.१०",
    "sanskrit": "तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि । धियो यो नः प्रचोदयात् ॥",
}
MANTRA = CURRENT_MANTRA["sanskrit"]
EXPLANATION = [
    "आजको मन्त्र ऋग्वेदबाट लिइएको प्रसिद्ध गायत्री मन्त्र हो।",
    "हामी दिव्य प्रकाशको ध्यान गर्दछौँ, जसले हाम्रो बुद्धिलाई सही दिशामा प्रेरणा देओस्।",
    "यसले हामीलाई सम्झाउँछ—सकारात्मक सोच, विवेक र असल कर्मले नै जीवन उज्यालो बनाउँछ।",
    "हरेक बिहान मनमा एउटा राम्रो संकल्प लिनुहोस्। अनि आफ्नो दिनलाई अर्थपूर्ण बनाउनुहोस्।",
]

def cmd(*parts):
    process = subprocess.run([str(p) for p in parts], capture_output=True, text=True)
    if process.returncode:
        raise RuntimeError(f"Command failed: {process.args[:5]}\n{process.stderr[-2400:]}")
    return process.stdout

def ffprobe_duration(path):
    return float(cmd("ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1:nokey=1", path).strip())

def fetch_photos(tmp):
    paths = []
    session = requests.Session()
    session.headers.update({"User-Agent": "MANTRAS-TIKTOK sample generator (legal Unsplash media)"})
    for index, (url, creator, source) in enumerate(PHOTOS):
        resp = session.get(url, timeout=35)
        resp.raise_for_status()
        if not resp.headers.get("content-type", "").startswith("image/"):
            raise RuntimeError(f"Media was not an image: {source}")
        if len(resp.content) < 20000:
            raise RuntimeError(f"Downloaded photo too small: {source}")
        path = tmp / f"photo{index}.jpg"
        path.write_bytes(resp.content)
        with Image.open(path) as image:
            image.verify()
        paths.append(path)
        print(f"Photo {index+1}: {creator}; {len(resp.content)} bytes; {source}", flush=True)
    return paths

async def synthesize(text, path, voice, rate="-8%", pitch="-2Hz"):
    from .owner_voice_policy import block_unverified_voice
    block_unverified_voice("historical cinematic sample Edge TTS")
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path))
    if not path.exists() or path.stat().st_size < 3000:
        raise RuntimeError(f"No generated voice from {voice}")
    return path

def pcm(audio):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio),
         "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
        check=True, capture_output=True).stdout

def write_speech(t):
    chant = t / "sanskrit.mp3"
    human_file = CHANT_ASSET
    chant_type = "human CC0 source chant"
    if human_file.is_file() and human_file.stat().st_size > 1000:
        chant = human_file
    else:
        raise RuntimeError("Human Sanskrit chant audio is mandatory. Upload the licensed source audio to " + str(human_file))
    spoken_files = []
    for i, line in enumerate(EXPLANATION):
        p = t / f"nepali{i}.mp3"
        speak_nepali(line, p)
        spoken_files.append(p)
    def silence(seconds):
        return bytes(int(seconds * SR) * 4)
    intro = silence(3.0)
    chant_bytes = pcm(chant)
    inbetween = silence(1.0)
    meanings = []
    meaning_durations = []
    for path in spoken_files:
        block = pcm(path)
        meaning_durations.append(len(block) / SR / 4)
        meanings.append(block + silence(0.55))
    ending = silence(3.0)
    speech = intro + chant_bytes + inbetween + b"".join(meanings) + ending
    audio = t / "speech.wav"
    with wave.open(str(audio), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(speech)
    chant_sec = len(chant_bytes) / SR / 4
    timings = [
        ("intro", 3.0),
        ("chant", chant_sec),
        ("pause", 1.0),
        *[(f"meaning{i}", v + 0.55) for i, v in enumerate(meaning_durations)],
        ("outro", 3.0),
    ]
    print(json.dumps({"chant_source": chant_type, "sections": timings}, ensure_ascii=False), flush=True)
    return audio, timings

def music_array(duration, out):
    """Original devotional ambient pad and soft flute-like melody; fully synthesized, no samples."""
    total = int(duration * SR)
    t = np.arange(total, dtype=np.float32) / SR
    # Warm drone, breathing harmonic pad and slow meditative chord swells.
    drone = (0.07 * np.sin(2*np.pi*110*t)
             + 0.045 * np.sin(2*np.pi*164.81*t)
             + 0.03 * np.sin(2*np.pi*220*t))
    shimmer = (0.023 * np.sin(2*np.pi*330*t + 0.13*np.sin(2*np.pi*.22*t))
               + 0.01 * np.sin(2*np.pi*440*t))
    swell = (0.65 + .35*np.sin(2*np.pi*.075*t - .5)**2)
    audio = (drone + shimmer) * swell
    # Gentle original flute-like notes and echo, no copyrighted recording.
    tones = [392.00, 440.00, 523.25, 587.33, 523.25, 440.00, 392.00, 329.63]
    note_count = math.ceil(duration / 4.0)
    for i in range(note_count):
        start = 1.2 + i * 4.0
        if start >= duration:
            break
        dur = min(3.2, duration - start)
        a, b = int(start*SR), min(total, int((start+dur)*SR))
        tt = np.arange(b-a, dtype=np.float32)/SR
        fade = np.minimum(1, tt/.3) * np.minimum(1, np.maximum(0, (dur-tt)/.7))
        vib = .22 * np.sin(2*np.pi*5*tt)
        note = (0.06 * np.sin(2*np.pi*tones[i%len(tones)]*tt + vib)
                + 0.016 * np.sin(4*np.pi*tones[i%len(tones)]*tt))
        audio[a:b] += note * fade
    ramp = np.minimum(1, t/1.5)*np.minimum(1, np.maximum(0,(duration-t)/2.5))
    audio = np.clip(audio*ramp, -.8, .8)
    stereo = np.stack([audio, audio*.97], axis=-1)
    pcm16 = (stereo * 32767).astype("<i2")
    with wave.open(str(out), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm16.tobytes())

def fonts():
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSerifDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    raise RuntimeError("Missing Noto Devanagari fonts")

def wrapped(draw, text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if current and draw.textlength(trial, font=font) > max_width:
            lines.append(current); current = word
        else:
            current = trial
    if current: lines.append(current)
    return lines

def make_card(photo, name, body, path):
    with Image.open(photo) as im:
        base = ImageOps.fit(im.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS)
    # Colorize monochrome-looking photo instead of presenting grayscale Shiva.
    grade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grade)
    gd.rectangle((0, 0, W, H//2), fill=(10, 112, 198, 62))
    gd.rectangle((0, H//2, W, H), fill=(216, 110, 31, 42))
    base = Image.alpha_composite(base.convert("RGBA"), grade).convert("RGB")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # Clean cinematic grading: the scenery stays visible, text has a dark translucent plate.
    for y in range(H):
        intensity = 18 if y < 570 else int(18 + 140 * min(1, (y-570)/700))
        d.line([(0,y),(W,y)], fill=(5, 13, 24, intensity))
    result = Image.alpha_composite(base.convert("RGBA"), overlay)
    d = ImageDraw.Draw(result)
    font_path = fonts()
    tag = ImageFont.truetype(font_path, 37)
    title = ImageFont.truetype(font_path, 62)
    bodyfont = ImageFont.truetype(font_path, 68 if name=="chant" else 52)
    small = ImageFont.truetype(font_path, 31)
    d.text((W/2, 144), "ॐ", font=ImageFont.truetype(font_path, 135),
           anchor="mm", fill="#F8D28B", stroke_width=1, stroke_fill="#B77F37")
    d.text((W/2, 460), CURRENT_MANTRA["reference"], font=tag, anchor="mm", fill="#FAE3B5")
    labels = {"intro":CURRENT_MANTRA["title"], "chant":"संस्कृत मन्त्र",
              "outro":"ॐ शान्तिः", "pause":CURRENT_MANTRA["title"]}
    heading = labels.get(name, "नेपाली भावार्थ")
    d.text((W/2, 673), heading, font=title, anchor="mm", fill="#F6CF8C")
    d.line((210, 748, 870, 748), fill=(239, 189, 106, 170), width=2)
    lines = wrapped(d, body, bodyfont, 770)
    while len(lines) > 7 and bodyfont.size > 38:
        bodyfont=ImageFont.truetype(font_path, bodyfont.size-4)
        lines=wrapped(d, body, bodyfont, 770)
    line_spacing = max(75, int(bodyfont.size*1.65))
    y0 = 1080 - line_spacing*(len(lines)-1)/2
    for i, line in enumerate(lines):
        d.text((W/2, y0+i*line_spacing), line, font=bodyfont, anchor="mm",
               fill="#FFF9F0", stroke_width=1, stroke_fill="#19212F")
    d.text((W/2, 1738), "नेपाली अर्थ",
           font=small, anchor="mm", fill="#F8D28B")
    result.convert("RGB").save(path, "JPEG", quality=91)

def render_segment(still, duration, output):
    # Dynamic slow camera movement on real photography rather than text slides.
    z = "min(zoom+0.00005,1.075)"
    filtergraph = (
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={W}x{H}:fps={FPS},format=yuv420p"
    )
    cmd("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-loop", "1", "-framerate", str(FPS), "-i", still,
        "-t", f"{duration:.3f}", "-vf", filtergraph,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-r", str(FPS), "-an", output)

def chant_source_label(timings):
    return "Human licensed chant" if CHANT_ASSET.exists() else "Neural Sanskrit reading (NOT production-ready)"

def main():
    raise RuntimeError(
        "Retired historical photo slideshow: violates the approved 3D visual lock "
        "and no-subtitle requirement. Use a validated owner-voice 3D pipeline; "
        "never regenerate or publish this sample as a final video."
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="premium_mantra_") as td:
        t = Path(td)
        photos = fetch_photos(t)
        narration, timings = write_speech(t)
        total = sum(x[1] for x in timings)
        bed = t/"ambient.wav"
        music_array(total, bed)
        master = t/"master.wav"
        # Low-level original instrumental bed with sidechain ducking and strict peak protection.
        cmd("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", narration, "-i", bed, "-filter_complex",
            "[0:a]loudnorm=I=-16:TP=-2.0:LRA=8,aresample=48000[voice];"
            "[1:a]volume=0.35[bed];"
            "[bed][voice]sidechaincompress=threshold=0.015:ratio=7:attack=30:release=430[duck];"
            "[voice][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.90[out]",
            "-map", "[out]", "-c:a", "pcm_s16le", master)
        pieces=[]
        for index,(name,secs) in enumerate(timings):
            if name=="intro":
                body="नयाँ दिन, नयाँ प्रेरणा"
            elif name=="chant":
                body=MANTRA
            elif name=="pause":
                body="यस मन्त्रको अर्थ सुन्नुहोस्"
            elif name=="outro":
                body="सत्य, ज्ञान र सकारात्मक सोच"
            else:
                body=EXPLANATION[int(name.replace("meaning",""))]
            pic=photos[index%len(photos)] if name!="chant" else photos[0]
            still=t/f"frame{index:02d}.jpg"
            make_card(pic,name,body,still)
            part=t/f"part{index:02d}.mp4"
            render_segment(still,secs,part)
            pieces.append(part)
        listfile=t/"files.txt"
        listfile.write_text("".join("file '"+str(p)+"'\n" for p in pieces), encoding="utf-8")
        silent=t/"scenes.mp4"
        cmd("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat",
            "-safe", "0", "-i", listfile, "-c:v", "copy", silent)
        cmd("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", silent, "-i", master, "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", OUT)
        result = {
            "video": OUT.name,
            "seconds": round(ffprobe_duration(OUT),2),
            "video_resolution": f"{W}x{H}",
            "size_bytes": OUT.stat().st_size,
            "tiktok_status":"NOT POSTED - REVIEW SAMPLE",
            "music": "original synthesized instrumental, automatically ducked",
            "voice": "ne-NP-SagarNeural",
            "chant": chant_source_label(timings),
            "image_creators": [creator for _,creator,_ in PHOTOS]
        }
        if result["seconds"] < 20 or result["size_bytes"] < 800000:
            raise RuntimeError("Render failed QA: suspiciously short or small")
        OUT.with_suffix(".json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
