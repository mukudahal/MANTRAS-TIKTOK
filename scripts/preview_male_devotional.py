"""Restore the earlier male Nepali narrator and devotional music; listening preview only."""
import asyncio
import json
from pathlib import Path
import subprocess

from scripts.prepare_chant_review import cached_original, validate_original
from scripts.benchmark_audio import measure
from src.chant_gate import audio_duration, sha256_file
from src.cinematic_pilot import music_array
from src.maha_v4_video import concat_audio, normalized_audio
from src.owner_voice_policy import MALE_PREVIEW_VOICE, require_male_preview
from src.voice import speak_nepali

ROOT = Path(__file__).resolve().parents[1]


def main():
    entry = json.loads((ROOT / "data/gita_2_64_premium_narration.json").read_text())
    require_male_preview(MALE_PREVIEW_VOICE, True, entry["context"])
    require_male_preview(MALE_PREVIEW_VOICE, True, entry["meaning"] + " " + entry["reflection"])
    import edge_tts
    from edge_tts.network import SSL_CTX
    # Add the managed environment's trusted CA roots; keep TLS verification on.
    SSL_CTX.load_default_certs()
    voices = asyncio.run(edge_tts.list_voices())
    voice = next((v for v in voices if v.get("ShortName") == MALE_PREVIEW_VOICE), None)
    if voice is None or voice.get("Gender") != "Male" or voice.get("Locale") != "ne-NP":
        raise ValueError("Selected male Nepali voice unavailable; no fallback")
    source = json.loads((ROOT / "data/audio_sources.json").read_text())["sources"]["gita_2_64_commons"]
    out = ROOT / "output/male-devotional-preview"
    out.mkdir(parents=True, exist_ok=True)
    final = out / "MANTRAS_MALE_CHANT_MUSIC_PREVIEW.mp3"
    if final.exists():
        raise ValueError("Inspect existing preview instead of overwriting it")
    original = cached_original(source, out / "public-source-cache")
    validate_original(original, source)
    chant = out / "original-chant.wav"; chant.write_bytes(original)
    intro, explanation = out / "introduction.mp3", out / "meaning-reflection.mp3"
    speak_nepali(entry["context"], intro, preview_only=True)
    speak_nepali(entry["meaning"] + " " + entry["reflection"], explanation, preview_only=True)
    assembled = out / "spoken.wav"
    seconds = concat_audio(intro, [chant, explanation], assembled, gap=.5)
    bed = out / "original-devotional-music.wav"
    music_array(seconds, bed)
    master = out / "master.wav"
    normalized_audio(assembled, master, music_path=bed)
    measured = measure(master, seconds)
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(master),
                    "-codec:a", "libmp3lame", "-b:a", "192k", str(final)], check=True, timeout=60)
    if sha256_file(chant) != source["sha256"]:
        raise ValueError("Original chant changed")
    report = {"status": "HELD_LISTENING_PREVIEW", "owner_cloning_used": False,
              "narrator": MALE_PREVIEW_VOICE, "narrator_gender": voice["Gender"],
              "chant_creator": source["creator"], "chant_source": source["source"],
              "chant_license": source["license"], "chant_license_url": source["license_url"],
              "chant_gender_independently_verified": False,
              "music": "original cinematic_pilot.music_array devotional drone/flute recipe; ducked under voices",
              "sequence": ["short sourced context introduction", "original human Sanskrit recitation",
                           "natural Nepali meaning", "practical reflection"],
              "context_source": entry["context_source"], "verse_source": entry["verse_source"],
              "seconds": audio_duration(final), "master_measurements": measured,
              "duration_truncated": False, "sanskrit_time_stretched": False,
              "automatic_speech_coverage_verified": False,
              "production_service_rights_verified": False, "release_approved": False,
              "publishing_enabled": False}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    (out / "ATTRIBUTION.txt").write_text(
        "Sanskrit recording: " + source["creator"] + "\n" + source["source"] + "\n"
        + source["license"] + " " + source["license_url"] + "\n"
        + "Adaptation: narration introduction/meaning and original instrumental backing added.\n"
        + "Sagar service: listening preview only; production terms not established.\n"
        + "No owner recording or voice clone was used. No publication approval.\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
