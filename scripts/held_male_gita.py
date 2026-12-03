"""One held, budget-bounded male Nepali narration evaluation. No posting."""
import json
import os
import re
import sys
from pathlib import Path
from urllib import error, request

from src.chant_gate import audio_duration, sha256_file
from src.elevenlabs_preflight import summarize

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.elevenlabs.io"
MAX_CHARS = 600
MODEL = "eleven_v3"


def compile_script(entry):
    for field in ("speaker", "listener", "context_source", "verse_source", "context", "meaning", "reflection"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            raise ValueError("Missing sourced narration context: " + field)
    if entry.get("status") != "held" or entry.get("voice_gender") != "male":
        raise ValueError("Only held male narration allowed")
    if not entry["meaning"].startswith(("यसको अर्थ", "अर्थात्")):
        raise ValueError("Meaning must follow the speaker/listener/context introduction")
    for source in ("context_source", "verse_source"):
        if not entry[source].startswith("https://heritage.iitk.ac.in/SBG/"):
            raise ValueError("Unrecognized pilot scripture source")
    text = " ".join(entry[k].strip() for k in ("context", "meaning", "reflection"))
    if len(text) > MAX_CHARS or not re.search(r"[\u0904-\u0939]", text):
        raise ValueError("Narration outside held character budget")
    return text


def verify_free_quota(data, text):
    report = summarize(data)
    if (report["tier"] != "free"
        or data.get("allowed_to_extend_character_limit") is not False
        or data.get("can_use_usage_based_billing") is not False
        or report["remaining_characters"] < 3 * len(text)):
        raise ValueError("Free-only quota or hard no-overage condition not verified")
    return report


def select_male_voice(voices):
    eligible = []
    for voice in voices:
        labels = voice.get("labels") or {}
        vid = voice.get("voice_id", "")
        if (voice.get("category") == "premade" and labels.get("gender") == "male"
            and voice.get("free_users_allowed") is not False
            and isinstance(vid, str) and re.fullmatch(r"[A-Za-z0-9]{10,64}", vid)):
            language = str(labels.get("language", "")).lower()
            usage = str(labels.get("use_case", "")).lower()
            rank = (language in ("ne", "nep", "nepali", "ne-np"),
                    "narrat" in usage or "story" in usage, vid)
            eligible.append((rank, voice))
    if not eligible:
        raise ValueError("No eligible premade male voice; never substitute female")
    return max(eligible, key=lambda x: x[0])[1]


def get_json(key, path):
    req = request.Request(API + path, headers={"xi-api-key": key, "Accept": "application/json"})
    with request.urlopen(req, timeout=25) as res:
        return json.loads(res.read(2 * 1024 * 1024))


def main():
    from src.owner_voice_policy import block_unverified_voice
    block_unverified_voice("premade ElevenLabs narrator")
    from src.maha_v4_video import concat_audio, normalized_audio
    from scripts.benchmark_audio import measure
    key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise ValueError("ELEVENLABS_API_KEY missing")
    entry = json.loads((ROOT / "data/gita_2_64_premium_narration.json").read_text(encoding="utf-8"))
    text = compile_script(entry)
    out = ROOT / "output/held-male-gita"
    out.mkdir(parents=True, exist_ok=True)
    chant = ROOT / "output/held-source/original-chant.wav"
    if sha256_file(chant) != entry["chant_sha256"]:
        raise ValueError("Original Sanskrit recording hash mismatch")
    (out / "nepali-script.txt").write_text(text + "\n", encoding="utf-8")
    quota = verify_free_quota(get_json(key, "/v1/user/subscription"), text)
    voice = select_male_voice(get_json(key, "/v2/voices?category=premade&gender=male&page_size=100").get("voices", []))
    body = {"text": text, "model_id": MODEL, "language_code": "ne",
            "voice_settings": {"stability": 0.5}}
    req = request.Request(API + "/v1/text-to-speech/" + voice["voice_id"] + "?output_format=mp3_44100_128",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"}, method="POST")
    # Exactly one generation request. No automatic retries after unknown outcome.
    (out / "intent.json").write_text(json.dumps({"model": MODEL, "voice_id": voice["voice_id"],
        "characters": len(text), "state": "in_flight", "release_approved": False}), encoding="utf-8")
    with request.urlopen(req, timeout=90) as res:
        if not res.headers.get("Content-Type", "").startswith("audio/"):
            raise ValueError("Unexpected speech response")
        audio = res.read(4 * 1024 * 1024 + 1)
    if not 4096 <= len(audio) <= 4 * 1024 * 1024:
        raise ValueError("Unexpected narration size")
    narration = out / "nepali-male.mp3"
    narration.write_bytes(audio)
    seconds = audio_duration(narration)
    combined = out / "combined-raw.wav"
    duration = concat_audio(chant, [narration], combined, gap=.4)
    master = out / "gita-2-64-held-male-master.wav"
    normalized_audio(combined, master)
    report = {"status": "HELD", "provider": "elevenlabs", "model": MODEL,
        "voice_id": voice["voice_id"], "voice_gender": "male (provider label)",
        "native_accent_certified": False, "naturalness_certified": False,
        "script_characters": len(text), "narration_seconds": seconds,
        "chant_sha256": sha256_file(chant), "duration_target_met": 30 <= duration <= 60,
        "quota_before": quota, "master": measure(master, duration),
        "music": "original recording retained; no new music added",
        "rights": "Free-tier noncommercial listening evaluation only; ElevenLabs attribution required",
        "release_approved": False}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except error.HTTPError as exc:
        print(f"Held ElevenLabs preview blocked: HTTP {exc.code}; no retry", file=sys.stderr)
        raise SystemExit(1)
