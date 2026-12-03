import unittest
from src.elevenlabs_preflight import summarize


class ElevenLabsPreflightTests(unittest.TestCase):
    def test_report_never_approves_generation(self):
        r = summarize({"tier": "free", "character_count": 100, "character_limit": 10000})
        self.assertEqual(r["remaining_characters"], 9900)
        self.assertFalse(r["generation_enabled"])
        self.assertFalse(r["public_release_approved"])

    def test_invalid_quota(self):
        for value in (None, True, -1, "100"):
            with self.assertRaises(ValueError):
                summarize({"tier": "free", "character_count": value, "character_limit": 10000})
