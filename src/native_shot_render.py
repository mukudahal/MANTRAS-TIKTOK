"""Private, resumable native 4K render of an already-authored Blender shot.

Technical output only; no scene or voice approval is generated.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .production_shots import frame_count
from .render_chunks import digest, identity, frame_chunks, valid_frame, write_checkpoint
from .video_reserve import private_root, locked, ROOT

RENDERER = ROOT / "scripts/blender_production_frames.py"


def settings(backend, samples, first, last):
    frame_chunks(first, last, 12)
    if backend not in {"CPU", "CUDA", "OPTIX"}:
        raise ValueError("Choose an explicit qualified backend")
    if type(samples) is not int or not 8 <= samples <= 512:
        raise ValueError("Invalid Cycles samples")
    return {"backend": backend, "samples": samples, "first": first, "last": last,
            "width": 2160, "height": 3840, "fps": 30}


def resume_native(folder, key, frames):
    path = folder / "checkpoint.json"
    if path.is_symlink():
        raise ValueError("Checkpoint must not be a symlink")
    if path.exists():
        data = json.loads(path.read_text())
        if data.get("identity") != key or not isinstance(data.get("frames"), dict):
            raise ValueError("Render inputs changed; use a new shot directory")
    else:
        data = {"identity": key, "frames": {}}
    missing = []
    for n in frames:
        f = folder / f"frame-{n:04d}.png"
        if f.is_symlink():
            raise ValueError("Frame must not be a symlink")
        if not valid_frame(f, data["frames"].get(str(n)), 2160, 3840):
            data["frames"].pop(str(n), None)
            f.unlink(missing_ok=True)
            missing.append(n)
    write_checkpoint(path, data)
    return data, missing


def render(root, blend, blender, first, last, backend, samples=64,
           *, runner=subprocess.run):
    root = private_root(root)
    blend, blender = Path(blend).resolve(), Path(blender).resolve()
    if (not blend.is_file() or blend.suffix.lower() != ".blend"
            or not blend.is_relative_to(root)
            or not blender.is_file() or not os.access(blender, os.X_OK)):
        raise ValueError("Private trusted .blend and executable Blender required")
    cfg = settings(backend, samples, first, last)
    cfg["blender_sha256"] = digest(blender)
    key = identity(blend, RENDERER, cfg)
    frames = list(range(first, last + 1))
    with locked(root):
        folder = root / ("shot-" + key[:24])
        folder.mkdir(mode=0o700, exist_ok=True)
        if folder.is_symlink() or folder.stat().st_mode & 0o077:
            raise ValueError("Shot cache must be private")
        data, missing = resume_native(folder, key, frames)
        for i in range(0, len(missing), 12):
            chunk = missing[i:i+12]
            with tempfile.NamedTemporaryFile(mode="w", dir=folder, suffix=".json") as request:
                json.dump({**cfg, "directory": str(folder), "frames": chunk}, request)
                request.flush()
                runner([str(blender), "--background", "--disable-autoexec", str(blend),
                        "--python-exit-code", "1", "--python", str(RENDERER),
                        "--", request.name], check=True, timeout=7200)
            for n in chunk:
                path = folder / f"frame-{n:04d}.png"
                sha = digest(path)
                if path.is_symlink() or not valid_frame(path, sha, 2160, 3840):
                    raise ValueError("Blender returned an invalid native frame")
                data["frames"][str(n)] = sha
                write_checkpoint(folder / "checkpoint.json", data)
        if identity(blend, RENDERER, cfg) != key or digest(blender) != cfg["blender_sha256"]:
            raise ValueError("Render inputs changed during execution")
        output = folder / "shot.mp4"
        report = folder / "shot.json"
        if output.exists() or report.exists():
            if (output.is_symlink() or report.is_symlink() or not output.is_file()
                    or not report.is_file()):
                raise ValueError("Incomplete prior encoding; inspect the private cache")
            old = json.loads(report.read_text())
            if (old.get("render_identity") != key or old.get("sha256") != digest(output)
                    or frame_count(output) != len(frames)):
                raise ValueError("Existing shot changed; inspect the private cache")
            return old
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            target = Path(temp) / "shot.mp4"
            runner(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                    "-framerate", "30", "-start_number", str(first),
                    "-i", str(folder / "frame-%04d.png"), "-frames:v", str(len(frames)),
                    "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)],
                   check=True, timeout=7200)
            if frame_count(target) != len(frames):
                raise ValueError("Encoded frame count mismatch")
            runner(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(target),
                    "-map", "0:v:0", "-f", "null", "-"], check=True, timeout=7200)
            result = {"status": "HELD", "render_identity": key,
                      "file": str(output.relative_to(root)), "sha256": digest(target),
                      "frames": len(frames), "width": 2160, "height": 3840,
                      "fps": 30, "backend": backend, "release_approved": False}
            tmp_report = Path(temp) / "shot.json"
            tmp_report.write_text(json.dumps(result, indent=2))
            os.link(tmp_report, report)
            try:
                os.link(target, output)
            except Exception:
                report.unlink()
                raise
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--blend", required=True, type=Path)
    p.add_argument("--blender", required=True, type=Path)
    p.add_argument("--first", type=int, required=True)
    p.add_argument("--last", type=int, required=True)
    p.add_argument("--backend", choices=("CPU", "CUDA", "OPTIX"), required=True)
    p.add_argument("--samples", type=int, default=64)
    a = p.parse_args()
    os.umask(0o077)
    print(json.dumps(render(a.root, a.blend, a.blender, a.first, a.last,
                            a.backend, a.samples)))


if __name__ == "__main__":
    main()
