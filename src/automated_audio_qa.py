"""Offline machine audio screening; never assert human review or public approval."""
import hashlib
import json
import math
import unicodedata
from pathlib import Path

from .chant_gate import ChantRejected, validate_cues, sha256_file


def normalized(text):
    # Preserve letters, vowel signs, nasalization and other combining marks.
    # Sanskrit sandhi spacing and punctuation are not pronunciation evidence.
    return "".join(c for c in unicodedata.normalize("NFC", text)
                   if unicodedata.category(c)[0] in ("L", "M", "N"))


def error_rate(reference, hypothesis):
    a, b = normalized(reference), normalized(hypothesis)
    if not a:
        raise ValueError("Empty reference")
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        nxt = [i]
        for j, y in enumerate(b, 1):
            nxt.append(min(row[j] + 1, nxt[j-1] + 1, row[j-1] + (x != y)))
        row = nxt
    return row[-1] / len(a)


def classical_cues(lines, tokens, duration):
    """Require exact unconstrained CTC transcript; derive boundaries from emitted tokens.

    Tokens are (piece, start, end) from actual CTC frames. A token crossing a
    phrase boundary is rejected rather than splitting its time by guesswork.
    """
    if not math.isfinite(duration) or duration <= 0 or not lines or not tokens:
        raise ChantRejected("Missing machine alignment evidence")
    pieces = []
    prev_end = 0.0
    for piece, start, end in tokens:
        if not all(math.isfinite(x) for x in (start, end)) or not 0 <= start < end <= duration + .01 or start < prev_end - .001:
            raise ChantRejected("Invalid CTC token timing")
        prev_end = end
        if normalized(piece):
            pieces.append((normalized(piece), start, end))
    if normalized("".join(p[0] for p in pieces)) != normalized("".join(lines)):
        raise ChantRejected("Sanskrit transcript differs from verified verse")
    cursor, cues = 0, []
    for line in lines:
        target, collected = normalized(line), ""
        start = None
        while len(collected) < len(target) and cursor < len(pieces):
            piece, begin, end = pieces[cursor]
            if start is None:
                start = begin
            collected += piece
            cursor += 1
        if collected != target or start is None:
            raise ChantRejected("Uncertain Sanskrit phrase boundary")
        cues.append({"text": line, "start_seconds": start, "end_seconds": end})
    if cursor != len(pieces):
        raise ChantRejected("Extra Sanskrit tokens")
    return validate_cues(cues, lines, duration)


def narration_result(reference, hypothesis, segment_logprobs, no_speech_probs):
    cer = error_rate(reference, hypothesis)
    # Experimental, conservative thresholds; not a human naturalness score.
    valid = (bool(segment_logprobs) and len(segment_logprobs) == len(no_speech_probs)
             and all(math.isfinite(x) and -0.6 <= x <= 0 for x in segment_logprobs)
             and all(math.isfinite(x) and 0 <= x <= .2 for x in no_speech_probs))
    return {"character_error_rate": cer, "confidence_pass": valid,
            "screen_pass": valid and cer <= .05,
            "naturalness_certified": False}


def screening_report(chant_path, source, verse, tokens, duration, narrations):
    if verse.get("kind") != "shloka" or verse.get("verification_status") != "verified" or verse.get("doctrinal_review") != "not_required":
        raise ChantRejected("Automatic screening limited to eligible classical shlokas; skip Vedic svara")
    if source.get("scripture_id") != verse["id"] or source.get("license") != "CC BY-SA 4.0" or not source.get("creator") or not source.get("license_url"):
        raise ChantRejected("Missing known recording provenance")
    if sha256_file(chant_path) != source["sha256"]:
        raise ChantRejected("Original recording identity mismatch")
    try:
        cues = classical_cues(verse["lines"], tokens, duration)
        chant_ok, reason = True, None
    except ChantRejected as exc:
        cues, chant_ok, reason = [], False, str(exc)
    return {"mode": "automated_screening", "human_review": False,
            "release_approved": False, "chant_sha256": source["sha256"],
            "scripture_id": verse["id"], "chant_transcript_match": chant_ok,
            "chant_reason": reason, "cues": cues, "narrations": narrations,
            "screen_pass": chant_ok and bool(narrations) and all(r["screen_pass"] for r in narrations),
            "vedic_accent_certified": False, "naturalness_certified": False}
