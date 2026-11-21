"""Strict production configuration. Publishing remains disabled by default."""
from dataclasses import dataclass
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Config:
    root: Path = ROOT
    voice: str = "ne-NP-SagarNeural"
    voice_rate: str = "-6%"
    voice_pitch: str = "-3Hz"
    width: int = 1080
    height: int = 1920
    fps: int = 30
    timezone: str = "Asia/Kathmandu"

    @property
    def publish_enabled(self) -> bool:
        return os.getenv("ENABLE_TIKTOK_PUBLISH", "false").lower() == "true"

    @property
    def production_enabled(self) -> bool:
        return os.getenv("ENABLE_AUTOMATION", "false").lower() == "true"
