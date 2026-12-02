import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.chant_gate import ChantRejected, approve_recording, audio_duration, validate_cues


class ChantGateTests(unittest.TestCase):
    def setUp(self):
        self.lines = ["त्र्यम्बकं यजामहे", "सुगन्धिं पुष्टिवर्धनम्"]
        self.cues = [
            {"text": self.lines[0], "start_seconds": .1, "end_seconds": 4.1},
            {"text": self.lines[1], "start_seconds": 4.3, "end_seconds": 7.5},
        ]

    def test_held_gita_template_matches_catalog_and_fails_closed(self):
        data = Path(__file__).resolve().parents[1] / "data"
        template_path = data / "chant_reviews" / "bhagavad_gita_2_64.template.json"
        review = json.loads(template_path.read_text(encoding="utf-8"))
        catalog = json.loads((data / "scripture_catalog.json").read_text(encoding="utf-8"))
        sources = json.loads((data / "audio_sources.json").read_text(encoding="utf-8"))["sources"]
        scripture = next(row for row in catalog["entries"] if row["id"] == review["mantra_id"])
        candidate = sources["gita_2_64_commons"]
        self.assertEqual(candidate["status"], "held")
        self.assertEqual(review["sha256"], candidate["sha256"])
        self.assertEqual(review["candidate_source"], candidate["source"])
        self.assertEqual([cue["text"] for cue in review["cues"]], scripture["lines"])
        for cue in review["cues"]:
            self.assertIsNone(cue["start_seconds"])
            self.assertIsNone(cue["end_seconds"])
        for key in ("is_human_recitation", "recording_listened_to", "words_checked_by_human",
                    "pronunciation_checked_by_human", "usage_rights_checked", "no_time_stretch"):
            self.assertIs(review[key], False)
        self.assertFalse(review["release_approved_by"])
        self.assertFalse(review["release_approved_at"])
        with tempfile.TemporaryDirectory() as folder:
            audio = Path(folder) / "fixture.wav"
            audio.write_bytes(b"x" * 8192)
            with self.assertRaisesRegex(ChantRejected, "not approved"):
                approve_recording(audio, template_path, scripture)

    def test_rejects_unaligned_text(self):
        bad = [dict(self.cues[0], text="गायत्री"), self.cues[1]]
        with self.assertRaises(ChantRejected):
            validate_cues(bad, self.lines, 8.0)

    def test_rejects_overlapping_words(self):
        bad = [self.cues[0], dict(self.cues[1], start_seconds=3.9)]
        with self.assertRaises(ChantRejected):
            validate_cues(bad, self.lines, 8.0)

    def test_rejects_non_finite_and_boolean_cues(self):
        for value in (float("nan"), "NaN", float("inf"), "-Infinity", True):
            for field in ("start_seconds", "end_seconds"):
                with self.subTest(value=value, field=field):
                    bad = [dict(self.cues[0], **{field: value}), self.cues[1]]
                    with self.assertRaisesRegex(ChantRejected, "finite numeric times"):
                        validate_cues(bad, self.lines, 8.0)

    def test_rejects_invalid_durations_from_ffprobe_and_cue_callers(self):
        for value in ("nan", "inf", "-inf", "0"):
            with self.subTest(value=value):
                probe = json.dumps({"streams": [{"codec_type": "audio"}],
                                    "format": {"duration": value}})
                with patch("src.chant_gate.subprocess.check_output", return_value=probe):
                    with self.assertRaisesRegex(ChantRejected, "invalid duration"):
                        audio_duration(Path("fixture.wav"))
                with self.assertRaisesRegex(ChantRejected, "invalid duration"):
                    validate_cues(self.cues, self.lines, float(value))

    def test_rejects_missing_structured_review(self):
        with tempfile.TemporaryDirectory() as folder:
            audio = Path(folder) / "chant.wav"
            audio.write_bytes(b"x" * 8192)
            review = Path(folder) / "review.json"
            for contents in ("[]", "{"):
                with self.subTest(contents=contents):
                    review.write_text(contents, encoding="utf-8")
                    with self.assertRaises(ChantRejected):
                        approve_recording(audio, review, {"id": "test", "lines": self.lines})

    def test_rejects_missing_required_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "chant.wav"
            audio.write_bytes(b"human" * 1024)
            report = root / "approval.json"
            report.write_text(json.dumps({"mantra_id": "test"}))
            with self.assertRaisesRegex(ChantRejected, "not approved"):
                approve_recording(audio, report, {"id": "test", "lines": self.lines})

    def test_rejects_changed_audio_after_review(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "chant.wav"
            audio.write_bytes(b"x" * 8192)
            report = root / "review.json"
            approval = dict(
                mantra_id="test", sha256="incorrect-hash", audio_kind="human_original",
                reviewer="human", reviewed_at="2026-11-22",
                license_evidence="https://example.org/permission",
                is_human_recitation=True, words_checked_by_human=True,
                pronunciation_checked_by_human=True, usage_rights_checked=True,
                no_time_stretch=True, recording_listened_to=True,
                speed_factor=1.0, cues=self.cues,
            )
            report.write_text(json.dumps(approval))
            with self.assertRaisesRegex(ChantRejected, "changed since"):
                approve_recording(audio, report, {"id": "test", "lines": self.lines})

    def test_accepts_exact_reviewed_audio_and_cues(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "chant.wav"
            audio.write_bytes(b"x" * 8192)
            review = {
                "mantra_id": "test", "sha256": hashlib.sha256(audio.read_bytes()).hexdigest(),
                "audio_kind": "human_original", "reviewer": "reviewer",
                "reviewed_at": "2026-11-22", "license_evidence": "permission",
                "is_human_recitation": True, "words_checked_by_human": True,
                "pronunciation_checked_by_human": True,
                "usage_rights_checked": True, "no_time_stretch": True,
                "recording_listened_to": True, "speed_factor": 1.0, "cues": self.cues,
            }
            path = root / "review.json"
            path.write_text(json.dumps(review))
            with patch("src.chant_gate.audio_duration", return_value=8.0):
                result = approve_recording(audio, path, {"id": "test", "lines": self.lines})
            self.assertEqual(result["duration"], 8.0)
            self.assertEqual(len(result["cues"]), 2)


if __name__ == "__main__":
    unittest.main()
