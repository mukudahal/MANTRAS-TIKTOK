"""Fail-closed licensing checks. Never assume an online image or chant is reusable."""
import json
from pathlib import Path
from .config import ROOT

VALID_RIGHTS = {"CC0", "CC-BY", "PUBLIC_DOMAIN", "LICENSED_WITH_PERMISSION"}

def read_licenses(path=ROOT / "data" / "media_licenses.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate_asset(relative_path: str, registry=None) -> Path:
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Asset paths must be inside the repository")
    full = (ROOT / path).resolve()
    if not full.is_relative_to(ROOT):
        raise ValueError("Asset outside repository")
    if not full.is_file() or not full.stat().st_size:
        raise FileNotFoundError(f"Approved media is missing: {relative_path}")
    registry = registry if registry is not None else read_licenses()
    info = registry.get(path.as_posix())
    if not isinstance(info, dict) or info.get("license") not in VALID_RIGHTS:
        raise PermissionError(f"Missing permitted-use license metadata: {relative_path}")
    if not info.get("creator") or not info.get("evidence"):
        raise PermissionError(f"Source attribution/license evidence missing: {relative_path}")
    return full

def media_for_mantra(mantra: dict, registry=None) -> tuple[Path, Path, Path | None]:
    """Caller supplies specific human chanting and legal photo/footage."""
    chant = validate_asset(mantra["chant_file"], registry)
    picture = validate_asset(mantra["background_file"], registry)
    music = mantra.get("music_file")
    return chant, picture, validate_asset(music, registry) if music else None
