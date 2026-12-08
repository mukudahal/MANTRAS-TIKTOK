"""Owner-authorized no-key Nepali narration candidate; never represents a cloned voice."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from .config import Config
from .voice import split_sentences, _speak_parts

async def synthesize(text, directory, attempts=3):
    directory = Path(directory)
    if not text.strip() or not 1 <= attempts <= 3:
        raise ValueError("Nonempty Nepali text and bounded attempts required")
    directory.mkdir(parents=True, exist_ok=False)
    for attempt in range(1, attempts + 1):
        try:
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                parts = await asyncio.wait_for(
                    _speak_parts(split_sentences(text), Path(tmp), Config()), timeout=120)
                output = directory / "nepali.mp3"
                # Preserve full speech and natural pauses; no echo or pitch alteration.
                cmd = ["ffmpeg", "-v", "error", "-n"]
                for part in parts:
                    cmd += ["-i", str(part)]
                chains = []
                for i in range(len(parts)):
                    pad = ",apad=pad_dur=0.4" if i < len(parts)-1 else ""
                    chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono{pad}[s{i}]")
                chains.append("".join(f"[s{i}]" for i in range(len(parts))) +
                              f"concat=n={len(parts)}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11[a]")
                cmd += ["-filter_complex", ";".join(chains), "-map", "[a]", "-ar", "48000",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(output)]
                subprocess.run(cmd, check=True, timeout=120)
                probe = json.loads(subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(output)],
                    timeout=30))
                duration = float(probe["format"]["duration"])
                if len(probe["streams"]) != 1 or probe["streams"][0]["codec_type"] != "audio" or not 5 <= duration <= 180:
                    raise ValueError("Invalid candidate audio duration or stream")
                subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(output),
                                "-f", "null", "-"], check=True, timeout=60)
                report = {"stage":"nepali_synthesis","provider":"edge-tts","voice":Config().voice,
                          "attempt":attempt,"duration_seconds":duration,
                          "sha256":hashlib.sha256(output.read_bytes()).hexdigest(),
                          "status":"candidate_generated","owner_clone":False,
                          "transcript_validated":False,"usage_rights_validated":False,
                          "release_approved":False}
                (directory / "report.json").write_text(json.dumps(report, indent=2))
                return report
        except Exception as exc:
            (directory / "nepali.mp3").unlink(missing_ok=True)
            print(json.dumps({"stage":"nepali_synthesis","attempt":attempt,
                              "error_type":type(exc).__name__}), flush=True)
            if attempt == attempts:
                raise
            await asyncio.sleep(2 ** attempt)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    plan = json.loads((Path(__file__).resolve().parents[1] / "data/gayatri_rebuild_plan.json").read_text())
    print(json.dumps(asyncio.run(synthesize(plan["nepali_narration"], args.output))))

if __name__ == "__main__":
    main()
