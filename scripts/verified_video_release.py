"""Prepare immutable public MP4 review assets from a trusted successful main run."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

IDS = ("rigveda_3_62_10", "bhagavad_gita_2_13", "bhagavad_gita_2_14", "bhagavad_gita_2_20")


def prepare(run, root, ledger, out):
    if (run["id"] != 48811879272 or run["head_sha"] != "d41580c21ba41d6fb029a86c9b5589948fd2a90d"
        or run["head_branch"] != "main" or run["event"] != "push" or run["conclusion"] != "success"
        or run["repository"]["full_name"] != "mukudahal/MANTRAS-TIKTOK"):
        raise ValueError("Untrusted production run")
    out.mkdir(exist_ok=False)
    sums = []
    for ident in IDS:
        folder = root / ("approved-" + ident)
        report = json.loads((folder / "report.json").read_text())
        video = folder / "pilot.mp4"
        digest = hashlib.sha256(video.read_bytes()).hexdigest()
        row = ledger[ident]
        if (report["content_id"] != ident or report["status"] != "TECHNICAL_GATES_PASSED"
            or digest != report["sha256"] or digest != row["sha256"]
            or row["state"] not in {"draft", "scheduled", "sent"} or not row.get("post_id")):
            raise ValueError("Video/draft identity mismatch: " + ident)
        name = ident + ".mp4"
        shutil.copyfile(video, out / name)
        sums.append(digest + "  " + name)
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")


if __name__ == "__main__":
    run, root, ledger, out = map(Path, sys.argv[1:])
    prepare(json.loads(run.read_text()), root, json.loads(ledger.read_text()), out)
