"""Assemble content-bound native 4K motion shots into a HELD production candidate.

This consumes actual rendered footage, not stills or generated approval flags.
It never publishes, creates review receipts, or approves semantic quality.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .cinematic_assembly import assemble, probe, sha
from .daily_editorial import editorial_catalog, load_editorial_policy, scene_hashes
from .buffer_direct_upload_plan import MAX_SINGLE_UPLOAD


def checked_path(root, name):
    if not isinstance(name, str) or not name:
        raise ValueError("Missing input path")
    p = Path(name)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Input must be inside the private workspace")
    candidate = root / p
    if any((root / Path(*p.parts[:i])).is_symlink() for i in range(1, len(p.parts)+1)):
        raise ValueError("Symlink inputs are not permitted")
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root):
        raise ValueError("Missing private input")
    return candidate


def frame_count(path, *, probe_media=probe):
    streams = probe_media(path)["streams"]
    if len(streams) != 1 or streams[0]["codec_type"] != "video":
        raise ValueError("Each shot must contain one silent video stream")
    s = streams[0]
    if (s["width"], s["height"]) != (2160, 3840) or any(
        Fraction(s[k]) != 30 for k in ("avg_frame_rate", "r_frame_rate")
    ):
        raise ValueError("Each shot must be native 4K portrait at 30 fps")
    if s.get("codec_name") != "h264" or s.get("pix_fmt") != "yuv420p":
        raise ValueError("Normalize shot encoding to H.264 yuv420p before assembly")
    frames = int(s.get("nb_frames") or 0)
    if frames <= 0:
        raise ValueError("Missing exact source frame count")
    return frames


def validate_manifest(root, manifest, material, *, probe_media=probe):
    root = Path(root).resolve()
    if manifest.get("editorial_key") != material["key"]:
        raise ValueError("Incorrect editorial identity")
    slot = material["slot"]
    shots = manifest.get("shots")
    minimum, maximum = (8, 12) if slot == "morning" else (15, 25)
    if not isinstance(shots, list) or not minimum <= len(shots) <= maximum:
        raise ValueError("Shot count outside locked production range")
    # Use existing content-specific scene review contract; this does not
    # independently certify motion, licensing, or religious accuracy.
    receipt = {
        "slot": slot, "editorial_key": material["key"],
        "canonical_text": material["canonical_text"],
        "daily_scene_review": {
            "script_sha256": manifest.get("script_sha256"),
            "reviewer": manifest.get("scene_reviewer"),
            "scenes": shots,
        },
    }
    expected = scene_hashes(receipt, material)
    inputs, total = [], 0
    for shot, digest in zip(shots, expected):
        p = checked_path(root, shot.get("file"))
        if sha(p) != digest:
            raise ValueError("Shot bytes do not match reviewed scene")
        n = frame_count(p, probe_media=probe_media)
        if type(shot.get("frames")) is not int or n != shot["frames"]:
            raise ValueError("Shot frame count differs from manifest")
        inputs.append(p)
        total += n
    lo, hi = (30, 60) if slot == "morning" else (60, 180)
    if not lo * 30 <= total <= hi * 30:
        raise ValueError("Total shot duration outside locked slot")
    audio = checked_path(root, manifest.get("audio"))
    if sha(audio) != manifest.get("audio_sha256"):
        raise ValueError("Soundtrack bytes do not match manifest")
    return inputs, audio, total


def decode(path):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                    "-i", str(path), "-map", "0:v:0", "-map", "0:a:0",
                    "-f", "null", "-"], check=True, timeout=3600)


def build(root, manifest, material, output):
    root, output = Path(root).resolve(), Path(output)
    inputs, audio, total = validate_manifest(root, manifest, material)
    output = output.resolve()
    if not output.is_relative_to(root) or output.exists() or output.with_suffix(".json").exists():
        raise ValueError("Choose an unused output inside the private workspace")
    if output.suffix.lower() != ".mp4":
        raise ValueError("Output must be MP4")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".shot-build-") as tmp:
        tmp = Path(tmp)
        # Copy to controlled filenames to avoid concat script path escaping.
        import shutil
        for i, path in enumerate(inputs):
            target = tmp / f"shot-{i:03d}.mp4"
            shutil.copyfile(path, target)
            if sha(target) != manifest["shots"][i]["sha256"]:
                raise ValueError("Shot changed while staging")
        soundtrack = tmp / "soundtrack"
        shutil.copyfile(audio, soundtrack)
        if sha(soundtrack) != manifest["audio_sha256"]:
            raise ValueError("Audio changed while staging")
        listing = tmp / "shots.txt"
        listing.write_text("".join(f"file 'shot-{i:03d}.mp4'\n" for i in range(len(inputs))))
        visual = tmp / "visual.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                        "-f", "concat", "-safe", "1", "-i", str(listing),
                        "-map", "0:v:0", "-c", "copy", "-an", str(visual)],
                       check=True, timeout=1800)
        if frame_count(visual) != total:
            raise ValueError("Concatenation changed source frame count")
        result = assemble(visual, soundtrack, tmp / "candidate.mp4", material["slot"])
        candidate = tmp / "candidate.mp4"
        if candidate.stat().st_size > MAX_SINGLE_UPLOAD:
            raise ValueError("Candidate exceeds qualified Buffer upload capacity")
        streams = probe(candidate)["streams"]
        v = next(s for s in streams if s["codec_type"] == "video")
        a = next(s for s in streams if s["codec_type"] == "audio")
        if int(v.get("nb_frames") or 0) != total or a.get("sample_rate") != "48000":
            raise ValueError("Final frame count or audio sample rate mismatch")
        decode(candidate)
        result.update({"editorial_key": material["key"], "script_sha256": material["script_sha256"],
                       "shot_sha256": [s["sha256"] for s in manifest["shots"]],
                       "frames": total, "full_decode_passed": True,
                       "upload_bytes": candidate.stat().st_size,
                       "release_approved": False})
        # Report first, then candidate: a crash cannot expose an unreported MP4.
        report = tmp / "final-report.json"
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2))
        os.link(report, output.with_suffix(".json"))
        try:
            os.link(candidate, output)
        except Exception:
            output.with_suffix(".json").unlink()
            raise
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    os.umask(0o077)
    root = args.root.resolve()
    if not root.is_dir() or root.stat().st_mode & 0o077:
        raise ValueError("A private workspace is required")
    from .daily_editorial import ROOT
    if root == ROOT or ROOT in root.parents:
        raise ValueError("Workspace must be outside the public repository")
    manifest = json.loads(args.manifest.read_text())
    verses, serial = editorial_catalog(load_editorial_policy())
    materials = {m["key"]: m for m in verses + serial}
    if manifest.get("editorial_key") not in materials:
        raise ValueError("Unknown or unapproved editorial script")
    print(json.dumps(build(root, manifest, materials[manifest["editorial_key"]], args.output)))


if __name__ == "__main__":
    main()
