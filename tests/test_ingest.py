import json
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from src import ingest
from src.mantra_registry import load_verified
from src.scripture_catalog import CATALOG

VERSE = {
    "id": "test_verse_1", "title": "परीक्षण", "source": "परीक्षण", "reference": "१.१",
    "sanskrit": "अ ब क । ड इ फ ॥", "lines": ["अ ब क ।", "ड इ फ ॥"],
    "meaning_lines": ["पहिलो अर्थ।", "दोस्रो अर्थ।"], "scripture_evidence": "https://example.org/test",
}

def fake_chant(path):
    sr = 44100
    t = np.arange(int(1.5 * sr)) / sr
    tone = (np.sin(2 * np.pi * 300 * t) * 12000).astype(np.int16)
    gap = np.zeros(int(0.7 * sr), dtype=np.int16)
    data = np.concatenate([tone, gap, tone])
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes(data.tobytes())

def fake_speak(text, dest):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=2",
                    "-b:a", "128k", str(dest)], check=True)

def fake_scene(path, color):
    Image.new("RGB", (1500, 2600), color).save(path, "JPEG")

class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        inc = self.root / "incoming"
        (inc / "chants").mkdir(parents=True)
        (inc / "scenes" / VERSE["id"]).mkdir(parents=True)
        (self.root / "data").mkdir()
        (self.root / "data" / "verified_mantras.json").write_text("[]", encoding="utf-8")
        (inc / "verses.json").write_text(json.dumps([VERSE], ensure_ascii=False), encoding="utf-8")
        fake_chant(inc / "chants" / f"{VERSE['id']}.wav")
        fake_scene(inc / "scenes" / VERSE["id"] / "a.jpg", (200, 40, 40))
        fake_scene(inc / "scenes" / VERSE["id"] / "b.jpg", (30, 60, 220))

    def tearDown(self):
        self.tmp.cleanup()

    def test_prepare_never_approves_and_promote_needs_review(self):
        self.assertEqual(ingest.prepare(self.root, speak=fake_speak), [VERSE["id"]])
        review = json.loads((self.root / "data" / "chant_reviews" / f"{VERSE['id']}.json").read_text(encoding="utf-8"))
        self.assertFalse(review["is_human_recitation"])
        self.assertEqual(len(review["cues"]), 2)
        self.assertIsNotNone(review["cues"][0]["start_seconds"])
        with self.assertRaises(PermissionError):
            ingest.promote(VERSE["id"], False, self.root)
        with self.assertRaises(Exception):
            ingest.promote(VERSE["id"], True, self.root)  # review not approved yet
        self.approve_chant()
        ingest.promote(VERSE["id"], True, self.root)
        self.assertEqual(len(load_verified(str(self.root / "data" / "verified_mantras.json"))), 1)
        self.assertFalse((self.root / "data" / "candidates" / f"{VERSE['id']}.json").exists())

    def approve_chant(self):
        path = self.root / "data" / "chant_reviews" / f"{VERSE['id']}.json"
        review = json.loads(path.read_text(encoding="utf-8"))
        review.update({k: True for k in ("is_human_recitation", "recording_listened_to",
                       "words_checked_by_human", "pronunciation_checked_by_human", "usage_rights_checked")})
        review.update({"reviewer": "Tester", "reviewed_at": "2026-11-28", "license_evidence": "own recording"})
        path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")

    def test_can_complete_legacy_row_in_place_without_changing_history(self):
        data = self.root / "data"
        original = {key: VERSE[key] for key in ("id", "source", "reference", "sanskrit")}
        original.update(verification_status="verified", nepali_explanation="परीक्षण।",
                        background_file="assets/legacy.jpg", music_file="assets/unreviewed.ogg")
        (data / "verified_mantras.json").write_text(json.dumps([original]), encoding="utf-8")
        ledger = data / "publication_history.json"
        ledger.write_text('[{"slot_key": "existing-reservation"}]', encoding="utf-8")
        self.assertEqual(ingest.prepare(self.root, speak=fake_speak), [VERSE["id"]])
        self.approve_chant()
        ingest.promote(VERSE["id"], True, self.root)
        promoted, = load_verified(data / "verified_mantras.json")
        for key in ("id", "source", "reference", "sanskrit", "background_file"):
            self.assertEqual(promoted[key], original[key])
        self.assertTrue(promoted["chant_review_file"])
        self.assertNotIn("music_file", promoted)
        self.assertEqual(ledger.read_text(encoding="utf-8"), '[{"slot_key": "existing-reservation"}]')
        self.assertEqual(ingest.prepare(self.root, speak=fake_speak), [])

    def test_catalog_uses_local_narration_and_rechecks_source_on_promotion(self):
        source = {
            "work": VERSE["source"], "edition": "test edition", "attribution": "test authors",
            "source_url": "https://example.org/source", "license": "test fixture",
            "license_url": "https://example.org/license",
        }
        entry = dict(VERSE, kind="shloka", source_id="fixture", iast="a ba ka | ḍa i pha ||",
                     verification_status="verified", doctrinal_review="pending",
                     nepali_explanation="पहिलो अर्थ। दोस्रो अर्थ।", category="test")
        path = self.root / CATALOG
        payload = {"version": 1, "sources": {"fixture": source}, "entries": [entry]}
        path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(PermissionError):
            ingest.prepare(self.root, catalog_ids=[VERSE["id"]])
        entry["doctrinal_review"] = "not_required"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "supply reviewed Nepali MP3s"):
            ingest.prepare(self.root, catalog_ids=[VERSE["id"]])
        narration = self.root / "incoming" / "narration" / VERSE["id"]
        narration.mkdir(parents=True)
        for index in (1, 2):
            fake_speak("", narration / f"{index}.mp3")
        self.assertEqual(ingest.prepare(self.root, catalog_ids=[VERSE["id"]]), [VERSE["id"]])
        self.approve_chant()
        candidate = self.root / "data" / "candidates" / f"{VERSE['id']}.json"
        item = json.loads(candidate.read_text(encoding="utf-8"))
        candidate.write_text(json.dumps(dict(item, iast="changed")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs from approved scripture"):
            ingest.promote(VERSE["id"], True, self.root)
        candidate.write_text(json.dumps(item), encoding="utf-8")
        ingest.promote(VERSE["id"], True, self.root)
        promoted, = load_verified(self.root / "data" / "verified_mantras.json")
        self.assertEqual(promoted["provenance"], source)
        self.assertEqual(promoted["iast"], entry["iast"])

    def test_reused_image_is_rejected(self):
        ingest.prepare(self.root, speak=fake_speak)
        other = dict(VERSE, id="test_verse_2", sanskrit="ग घ ङ । च छ ज ॥", lines=["ग घ ङ ।", "च छ ज ॥"])
        inc = self.root / "incoming"
        (inc / "verses.json").write_text(json.dumps([other], ensure_ascii=False), encoding="utf-8")
        fake_chant(inc / "chants" / "test_verse_2.wav")
        (inc / "scenes" / "test_verse_2").mkdir()
        fake_scene(inc / "scenes" / "test_verse_2" / "a.jpg", (200, 40, 40))  # same as an used image
        fake_scene(inc / "scenes" / "test_verse_2" / "b.jpg", (10, 200, 90))
        with self.assertRaises(ValueError):
            ingest.prepare(self.root, speak=fake_speak)

    def test_clean_removes_incoming_and_rerun_skips(self):
        self.assertEqual(ingest.prepare(self.root, speak=fake_speak, clean=True), [VERSE["id"]])
        self.assertFalse((self.root / "incoming" / "chants" / f"{VERSE['id']}.wav").exists())
        self.assertEqual(list((self.root / "incoming" / "scenes" / VERSE["id"]).glob("*")), [])
        self.assertTrue((self.root / "assets" / "chanting" / f"{VERSE['id']}.wav").is_file())
        self.assertEqual(ingest.prepare(self.root, speak=fake_speak, clean=True), [])

    def test_bad_lines_rejected(self):
        with self.assertRaises(ValueError):
            ingest.check_verse(dict(VERSE, lines=["अ ब", "ड इ फ ॥"]))

if __name__ == "__main__":
    unittest.main()
