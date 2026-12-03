"""Nepali narrator: sentence-by-sentence Edge-TTS with natural pauses and gentle voice polish."""
import asyncio
import re
import subprocess
import tempfile
from pathlib import Path
from .config import Config

PAUSE_SEC = 0.45
_SPLIT = re.compile(r"(?<=[।\.\?!])\s+")

def split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SPLIT.split(text.strip()) if p.strip()]
    if not parts:
        raise ValueError("Nepali narration cannot be empty")
    return parts

async def _speak_parts(parts: list[str], folder: Path, cfg: Config) -> list[Path]:
    import edge_tts
    files = []
    for i, part in enumerate(parts):
        f = folder / f"part_{i:02d}.mp3"
        await edge_tts.Communicate(part, cfg.voice, rate=cfg.voice_rate, pitch=cfg.voice_pitch).save(str(f))
        if not f.is_file() or f.stat().st_size < 500:
            raise RuntimeError(f"Neural narration part {i} was not generated")
        files.append(f)
    return files

def polish(parts: list[Path], dest: Path) -> Path:
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in parts:
        cmd += ["-i", str(p)]
    n = len(parts)
    chain = []
    for i in range(n):
        pad = f",apad=pad_dur={PAUSE_SEC}" if i < n - 1 else ""
        chain.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono{pad}[s{i}]")
    joined = "".join(f"[s{i}]" for i in range(n))
    chain.append(
        f"{joined}concat=n={n}:v=0:a=1,"
        "highpass=f=80,equalizer=f=200:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=-2,"
        "acompressor=threshold=-20dB:ratio=2:attack=10:release=150,"
        "aecho=0.8:0.85:55:0.12,"
        "aformat=channel_layouts=stereo[out]"
    )
    cmd += ["-filter_complex", ";".join(chain), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", str(dest)]
    subprocess.run(cmd, check=True)
    return dest

def speak_nepali(text: str, dest: Path, cfg: Config = Config(), *, preview_only: bool = False) -> Path:
    from .owner_voice_policy import require_male_preview
    require_male_preview(cfg.voice, preview_only, text)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    parts = split_sentences(text)
    with tempfile.TemporaryDirectory() as tmp:
        files = asyncio.run(_speak_parts(parts, Path(tmp), cfg))
        polish(files, dest)
    if not dest.is_file() or dest.stat().st_size < 500:
        raise RuntimeError("Neural narration was not generated")
    return dest
