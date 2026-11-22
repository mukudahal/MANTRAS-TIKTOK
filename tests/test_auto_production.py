"""No real uploads or TTS calls in automated tests."""
import tempfile
import unittest
from pathlib import Path
from src.auto_renderer import normalize_catalog_item, approved_catalog_item
from src.youtube_api import youtube_metadata, YouTubeSetupError

class AutomationReadinessTests(unittest.TestCase):
    def test_incomplete_verse_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "required"):
            normalize_catalog_item({"id":"incomplete","sanskrit":"ॐ"})

    def test_rejects_generated_sanskrit_without_review(self):
        row = {
            "id":"test", "source":"Rigveda", "reference":"7.59.12",
            "sanskrit":"ॐ त्र्यम्बकं", "title":"महामृत्युञ्जय मन्त्र",
            "lines":["ॐ त्र्यम्बकं"], "meaning_lines":["प्रार्थना"],
            "chant_file":"assets/a.wav", "chant_review_file":"data/r.json",
            "scene_images":["assets/a.png", "assets/b.png"],
            "narration_files":["assets/voice.wav"], "scripture_evidence":"https://example.org",
            "verification_status":"verified",
        }
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(Exception):
                approved_catalog_item(row, Path(folder))

class YouTubeMetadataTests(unittest.TestCase):
    def test_metadata_is_public_only_if_flag_explicit(self):
        x = youtube_metadata("Vedic Wisdom", "Nepali meaning", "public")
        self.assertEqual(x["status"]["privacyStatus"], "public")
        self.assertFalse(x["status"]["selfDeclaredMadeForKids"])
    def test_never_default_to_public(self):
        with self.assertRaises(YouTubeSetupError):
            youtube_metadata("Good", "Sample", None)

if __name__=="__main__":
    unittest.main()
