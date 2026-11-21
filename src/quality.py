"""Technical checks for completed preview MP4 (not a substitute for human listening)."""
from pathlib import Path
from .config import Config
from .video_pipeline import probe

def check_video(path: Path, cfg: Config = Config(), minimum_seconds: float = 1):
    path = Path(path)
    if not path.is_file() or path.stat().st_size < 2048:
        raise ValueError("Video is absent or suspiciously small")
    meta = probe(path)
    videos = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
    sounds = [s for s in meta.get("streams", []) if s.get("codec_type") == "audio"]
    if len(videos) != 1 or len(sounds) < 1:
        raise ValueError("Video must have exactly one video stream and an audio stream")
    if (videos[0]["width"], videos[0]["height"]) != (cfg.width, cfg.height):
        raise ValueError("Invalid TikTok dimensions")
    if videos[0]["codec_name"] != "h264":
        raise ValueError("TikTok preview must use H.264")
    d = float(meta["format"]["duration"])
    if d < minimum_seconds:
        raise ValueError("Truncated video")
    return {"valid": True, "duration_seconds": d,
            "video_codec": videos[0]["codec_name"], "audio_codec": sounds[0]["codec_name"]}
