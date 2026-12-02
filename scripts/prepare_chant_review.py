"""Prepare a checksum-verified, HELD review packet; never authorize publishing."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 5 * 1024 * 1024


def make_packet(audio, candidate, review, verse, output):
    if (candidate["status"] != "held"
            or candidate["scripture_id"] != verse["id"]
            or review["mantra_id"] != verse["id"]
            or verse["verification_status"] != "verified"
            or verse["doctrinal_review"] != "not_required"):
        raise ValueError("Not an eligible held candidate")
    if (len(audio) != candidate["size_bytes"]
            or hashlib.sha1(audio).hexdigest() != candidate["publisher_sha1"]
            or hashlib.sha256(audio).hexdigest() != candidate["sha256"]
            or review["sha256"] != candidate["sha256"]):
        raise ValueError("Original WAV identity mismatch")
    if audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        raise ValueError("Expected original WAV")
    flags = ("is_human_recitation", "recording_listened_to", "words_checked_by_human",
             "pronunciation_checked_by_human", "usage_rights_checked", "no_time_stretch")
    if (any(review.get(k) is not False for k in flags)
            or any(review.get(k) for k in ("reviewer", "reviewed_at", "license_evidence",
                                          "release_approved_by", "release_approved_at"))
            or [cue["text"] for cue in review["cues"]] != verse["lines"]
            or any(cue["start_seconds"] is not None or cue["end_seconds"] is not None
                   for cue in review["cues"])):
        raise ValueError("Review template must remain wholly unapproved")
    instructions = "\n".join([
        "HELD — REVIEW ONLY. NOT PRODUCTION MEDIA.",
        "Verse: " + verse["reference"], verse["sanskrit"], verse["iast"],
        "Text source: " + verse["scripture_evidence"],
        "Recording creator: " + candidate["creator"],
        "Recording source: " + candidate["source"],
        "License: " + candidate["license"] + " " + candidate["license_url"],
        "Original WAV SHA-256: " + candidate["sha256"],
        "Listen to the entire original WAV; verify all words and pronunciation.",
        "Record observed start/end times for each exact phrase in review.json.",
        "Document reviewer identity, date, rights evidence, attribution and share-alike.",
        "Set approval flags only after the corresponding real checks.",
        "Return review.json in a PR. Leave separate public-release authorization blank.",
        "If uncertain, leave flags false and report why.", "",
    ])
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("original.wav", audio)
        z.writestr("review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
        z.writestr("source.json", json.dumps(candidate, ensure_ascii=False, indent=2) + "\n")
        z.writestr("REVIEW.txt", instructions)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output/gita-2-64-review.zip"))
    args = parser.parse_args()
    data = ROOT / "data"
    candidate = json.loads((data / "audio_sources.json").read_text(encoding="utf-8"))["sources"]["gita_2_64_commons"]
    review = json.loads((data / "chant_reviews/bhagavad_gita_2_64.template.json").read_text(encoding="utf-8"))
    verse = next(v for v in json.loads((data / "scripture_catalog.json").read_text(encoding="utf-8"))["entries"] if v["id"] == candidate["scripture_id"])
    if args.audio:
        with args.audio.open("rb") as source:
            audio = source.read(MAX_BYTES + 1)
    else:
        request = urllib.request.Request(candidate["download_url"], headers={
            "User-Agent": "MANTRAS-TIKTOK-review/1.0 (https://github.com/mukudahal/MANTRAS-TIKTOK)"
        })
        with urllib.request.urlopen(request, timeout=60) as source:
            audio = source.read(MAX_BYTES + 1)
    if len(audio) > MAX_BYTES:
        raise ValueError("Audio exceeds download size limit")
    print(make_packet(audio, candidate, review, verse, args.output))


if __name__ == "__main__":
    main()
