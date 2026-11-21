"""Nepali narrator. Uses the same Edge-TTS interface as Ryan, but Nepali Sagar."""
import asyncio
from pathlib import Path
from .config import Config

async def _speak(text: str, dest: Path, cfg: Config) -> Path:
    if not text.strip():
        raise ValueError("Nepali narration cannot be empty")
    import edge_tts
    dest.parent.mkdir(parents=True, exist_ok=True)
    await edge_tts.Communicate(text, cfg.voice, rate=cfg.voice_rate, pitch=cfg.voice_pitch).save(str(dest))
    if not dest.is_file() or dest.stat().st_size < 500:
        raise RuntimeError("Neural narration was not generated")
    return dest

def speak_nepali(text: str, dest: Path, cfg: Config = Config()) -> Path:
    return asyncio.run(_speak(text, Path(dest), cfg))
