"""Mantra V4 production-safe preview: authentic chant, line-matched color motion.

This command creates a PRIVATE MP4 preview only. It never talks to TikTok.
Requires reviewed human Sanskrit chant and four distinct original color scenes.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .chant_gate import approve_recording, audio_duration
from .maha_v4_motion import (
    assert_devanagari_font, check_real_color_image, prepare_background, draw_frame
)

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30


def execute(*command, input_bytes=None):
    result = subprocess.run([str(item) for item in command], input=input_bytes,
                            capture_output=True, timeout=240)
    if result.returncode:
        raise RuntimeError(f"FFmpeg failed: {command[:5]}\n{result.stderr.decode(errors='replace')[-3000:]}")
    return result


def find_font() -> Path:
    options = [
        "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSerifDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
        ROOT / "assets" / "fonts" / "NotoSerifDevanagari-Regular.ttf",
    ]
    for option in options:
        if Path(option).is_file():
            return Path(option)
    raise FileNotFoundError("Install fonts-noto-core or supply a legally licensed Noto Devanagari font")


def verify_scenes(scripture: dict, storyboard: dict, font: Path) -> list:
    scenes = storyboard.get("scenes") or []
    if len(scenes) != len(scripture["lines"]):
        raise ValueError("Every Sanskrit line needs a unique original cinematic scene")
    images, paths = [], set()
    for index, (scene, line) in enumerate(zip(scenes, scripture["lines"])):
        if scene.get("line_index") != index or scene.get("kind") != "sanskrit":
            raise ValueError(f"Scene {index + 1} not mapped to corresponding Sanskrit phrase")
        path = ROOT / scene["image"]
        if path in paths:
            raise ValueError("Reusing one still for multiple phrases is not allowed")
        paths.add(path)
        images.append(prepare_background(check_real_color_image(path), W, H, ))
    assert_devanagari_font(font, [scripture["title"], scripture["reference"],
                                  *scripture["lines"], *scripture["meaning_lines"]])
    return images


def narration_timeline(
    chant_cues: list[dict], chant_duration: float, meaning_lines: list[str],
    clip_durations: list[float], gap=0.40
) -> tuple[list[dict], float]:
    if len(clip_durations) != len(meaning_lines) or len(meaning_lines) != len(chant_cues):
        raise ValueError("Must have one spoken Nepali explanation per Sanskrit phrase")
    schedule = [dict(cue, kind="sanskrit") for cue in chant_cues]
    cursor = chant_duration
    for index, (text, seconds) in enumerate(zip(meaning_lines, clip_durations)):
        if seconds <= 0.2:
            raise ValueError("One Nepali explanation audio clip is missing or truncated")
        schedule.append({
            "text": text,
            "kind": "nepali",
            "image_index": index,
            "start_seconds": cursor,
            "end_seconds": cursor + seconds,
        })
        cursor += seconds + gap
    return schedule, cursor


async def _sagar_nepali(lines: list[str], folder: Path) -> list[Path]:
    """Natural-rate Nepali explanation ONLY, never Sanskrit chanting."""
    from .voice import speak_nepali
    files = []
    for index, text in enumerate(lines):
        path = folder / f"nepali_{index+1:02d}.mp3"
        await asyncio.to_thread(speak_nepali, text, path)
        if not path.is_file() or path.stat().st_size < 1200:
            raise RuntimeError(f"No Nepali narration for explanation {index+1}")
        files.append(path)
    return files


def narration_files(lines: list[str], temp: Path, mode: str) -> list[Path]:
    if mode == "sagar-preview":
        if os.getenv("SAGAR_PREVIEW_PERMISSION", "false").lower() != "true":
            raise PermissionError("Explicitly enable Sagar preview only after confirming use permissions")
        return asyncio.run(_sagar_nepali(lines, temp))
    files = [ROOT / "assets" / "narration" / f"maha_meaning_{i+1:02d}.wav"
             for i in range(len(lines))]
    for file in files:
        if not file.is_file() or file.stat().st_size < 1200:
            raise FileNotFoundError(f"Human Nepali narration missing: {file}")
    return files


def concat_audio(chant: Path, meaning: list[Path], output: Path, gap: float) -> float:
    inputs = []
    chain = []
    for index, file in enumerate([chant, *meaning]):
        inputs.extend(["-i", str(file)])
        pad = f",apad=pad_dur={gap:.3f}" if index else ""
        chain.append(f"[{index}:a]aresample=48000,aformat=channel_layouts=stereo{pad}[a{index}]")
    inputs_tag = "".join(f"[a{i}]" for i in range(len(meaning)+1))
    filtergraph = ";".join(chain) + ";" + inputs_tag + f"concat=n={len(meaning)+1}:v=0:a=1[out]"
    execute("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            *inputs, "-filter_complex", filtergraph, "-map", "[out]",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", output)
    return audio_duration(output)


def normalized_audio(source: Path, destination: Path, *, music_path: Path | None = None,
                     sfx_path: Path | None = None) -> None:
    """Duck music under speech and master to -14 LUFS without changing speech timing."""
    with tempfile.TemporaryDirectory(prefix="mantra_mix_") as tempdir:
        mixed = Path(tempdir) / "mix.wav"
        duration = audio_duration(source)
        inputs = ["-i", source]
        chain = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[voice]"]
        primary = "voice"
        if music_path:
            fade = max(0, duration - 2.0)
            inputs.extend(["-stream_loop", "-1", "-i", music_path])
            chain.extend([
                "[voice]asplit=2[voicekey][voicemix]",
                f"[1:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"volume=0.07,afade=t=in:st=0:d=1,afade=t=out:st={fade:.3f}:d=2[bed]",
                "[bed][voicekey]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=450[duck]",
                "[voicemix][duck]amix=inputs=2:duration=first:normalize=0[withmusic]",
            ])
            primary = "withmusic"
        if sfx_path:
            sfx_index = 2 if music_path else 1
            inputs.extend(["-i", sfx_path])
            chain.extend([
                f"[{sfx_index}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.18[fx]",
                f"[{primary}][fx]amix=inputs=2:duration=first:normalize=0[withfx]",
            ])
            primary = "withfx"
        if music_path or sfx_path:
            chain.append(f"[{primary}]alimiter=limit=0.95:latency=1[out]")
            primary = "out"
        execute("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                *inputs, "-filter_complex", ";".join(chain), "-map", f"[{primary}]",
                "-t", f"{duration:.6f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", mixed)

        result = execute("ffmpeg", "-hide_banner", "-nostats", "-i", mixed, "-af",
                         "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json",
                         "-f", "null", "-")
        stderr = result.stderr.decode(errors="replace")
        matches = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', stderr, re.S)
        if not matches:
            raise RuntimeError("Could not measure first-pass loudness")
        values = json.loads(matches[-1])
        measurements = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
        if not all(k in values and math.isfinite(float(values[k])) for k in measurements):
            raise RuntimeError("Incomplete loudnorm measurements")
        params = ":".join([
            "loudnorm=I=-14", "TP=-1.5", "LRA=9",
            f"measured_I={values['input_i']}", f"measured_TP={values['input_tp']}",
            f"measured_LRA={values['input_lra']}",
            f"measured_thresh={values['input_thresh']}",
            f"offset={values['target_offset']}", "linear=true", "print_format=summary"
        ])
        execute("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", mixed, "-af", params, "-ar", "48000", "-ac", "2",
                "-c:a", "pcm_s16le", destination)


def render_mp4(scenes: list, cues: list[dict], soundtrack: Path,
               scripture: dict, font: Path, output: Path,
               *, max_seconds: float | None = None) -> dict:
    duration = audio_duration(soundtrack)
    if max_seconds is not None:
        duration = min(duration, max_seconds)
    frames = math.ceil(duration * FPS)
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "pipe:0", "-i", str(soundtrack),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{duration:.6f}", "-movflags", "+faststart", str(output)
    ]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    used = set()
    repeated_scenes = [scenes[i % len(scenes)] for i in range(len(cues))]
    error = None
    try:
        for frame_no in range(frames):
            second = frame_no / FPS
            # Both Sanskrit and corresponding Nepali explanations use the same story image.
            frame, idx = draw_frame(
                repeated_scenes, cues, second, font,
                scripture["title"], scripture["reference"], W, H
            )
            if frame.shape != (H, W, 3):
                raise RuntimeError("Invalid frame dimensions")
            used.add((idx, cues[idx]["kind"]))
            proc.stdin.write(frame.tobytes())
    except Exception as exc:
        error = exc
        proc.kill()
    finally:
        if proc.stdin and not proc.stdin.closed:
            try:
                proc.stdin.close()
            except BrokenPipeError:
                pass
        stderr = proc.stderr.read().decode(errors="replace")
        proc.wait()
    if error:
        raise RuntimeError(f"Rendering failed: {error}") from error
    if proc.returncode:
        raise RuntimeError(f"FFmpeg failed rendering: {stderr[-3000:]}")
    if max_seconds is None and len(used) < len(cues):
        raise RuntimeError("Not every Sanskrit/Nepali scene was actually displayed")
    return {"seconds": duration, "frames": frames, "scene_count": len(used), "preview_only": True}


def main():
    from .production_style import reject_legacy
    reject_legacy("legacy Maha V4 image/card preview")
    parser = argparse.ArgumentParser()
    parser.add_argument("--narration-mode", choices=("human", "sagar-preview"), default="human")
    parser.add_argument("--preview-seconds", type=float, default=None)
    parser.add_argument("--output", default="output/mahamrityunjaya_v4_review.mp4")
    args = parser.parse_args()
    if args.preview_seconds is not None and not (0 < args.preview_seconds <= 30):
        raise ValueError("Short smoke preview must be 0 < seconds <=30")
    scripture = json.loads((ROOT / "data/maha_v4_scripture.json").read_text(encoding="utf-8"))
    board = json.loads((ROOT / "data/maha_v4_storyboard.json").read_text(encoding="utf-8"))
    reviewed = approve_recording(
        ROOT / scripture["chant_path"], ROOT / scripture["chant_review_path"], scripture
    )
    font = find_font()
    images = verify_scenes(scripture, board, font)
    with tempfile.TemporaryDirectory(prefix="maha_v4_") as tempdir:
        folder = Path(tempdir)
        narration = narration_files(scripture["meaning_lines"], folder, args.narration_mode)
        durations = [audio_duration(file) for file in narration]
        cues, audio_end = narration_timeline(
            reviewed["cues"], reviewed["duration"], scripture["meaning_lines"], durations
        )
        assembled = folder / "assembled.wav"
        concat_audio(reviewed["path"], narration, assembled, gap=.4)
        music = ROOT / "assets/music/approved_tanpura.wav"
        if music.exists():
            # License approval is also required for a licensed soundtrack.
            license_meta = ROOT / "assets/music/approved_tanpura_license.json"
            if not license_meta.is_file():
                raise PermissionError("Music licence metadata missing")
        mastered = folder / "master.wav"
        normalized_audio(assembled, mastered, music_path=music if music.exists() else None)
        output = ROOT / args.output
        report = render_mp4(images, cues, mastered, scripture, font, output,
                            max_seconds=args.preview_seconds)
        report.update({"output": str(output), "human_chant_sha256": reviewed["sha256"],
                       "chant_human_reviewed_by": reviewed["reviewer"],
                       "published_to_tiktok": False})
        output.with_suffix(".json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
