import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import urllib.error
from unittest.mock import Mock
import zipfile

from scripts.prepare_chant_review import make_packet, cached_original


class ChantReviewPacketTests(unittest.TestCase):
    def setUp(self):
        data = Path(__file__).resolve().parents[1] / "data"
        self.candidate = json.loads((data / "audio_sources.json").read_text(encoding="utf-8"))["sources"]["gita_2_64_commons"]
        self.review = json.loads((data / "chant_reviews/bhagavad_gita_2_64.template.json").read_text(encoding="utf-8"))
        self.verse = next(v for v in json.loads((data / "scripture_catalog.json").read_text(encoding="utf-8"))["entries"] if v["id"] == self.review["mantra_id"])
        self.audio = b"RIFF0000WAVEtest-fixture"
        self.candidate.update(size_bytes=len(self.audio), publisher_sha1=hashlib.sha1(self.audio).hexdigest(), sha256=hashlib.sha256(self.audio).hexdigest())
        self.review["sha256"] = self.candidate["sha256"]

    def test_packet_contains_original_audio_and_held_review(self):
        with tempfile.TemporaryDirectory() as directory:
            path = make_packet(self.audio, self.candidate, self.review, self.verse, Path(directory) / "review.zip")
            with zipfile.ZipFile(path) as packet:
                self.assertEqual(packet.read("original.wav"), self.audio)
                self.assertEqual(json.loads(packet.read("review.json")), self.review)
                self.assertIn(b"NOT PRODUCTION MEDIA", packet.read("REVIEW.txt"))

    def test_rejects_changed_bytes_or_fabricated_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.zip"
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                make_packet(self.audio + b"x", self.candidate, self.review, self.verse, path)
            self.review["pronunciation_checked_by_human"] = True
            with self.assertRaisesRegex(ValueError, "wholly unapproved"):
                make_packet(self.audio, self.candidate, self.review, self.verse, path)
            self.assertFalse(path.exists())

    def test_cache_reuse_recovery_and_bounded_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory)
            fetch = Mock(side_effect=[urllib.error.URLError("temporary"), self.audio])
            pause = Mock()
            self.assertEqual(cached_original(self.candidate, cache, fetch=fetch, pause=pause), self.audio)
            self.assertEqual(fetch.call_count, 2)
            pause.assert_called_once_with(1)
            fetch.reset_mock(side_effect=True)
            self.assertEqual(cached_original(self.candidate, cache, fetch=fetch), self.audio)
            fetch.assert_not_called()
            path = cache / (self.candidate["sha256"] + ".wav")
            path.write_bytes(b"corrupt")
            fetch.return_value = self.audio
            self.assertEqual(cached_original(self.candidate, cache, fetch=fetch), self.audio)
            self.assertEqual(path.read_bytes(), self.audio)
            path.unlink()
            fetch.return_value = b"invalid"
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                cached_original(self.candidate, cache, fetch=fetch)
            self.assertFalse(path.exists())
