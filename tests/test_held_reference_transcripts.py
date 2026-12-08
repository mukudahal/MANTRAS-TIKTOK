"""Tests use synthetic references and hypotheses, never owner audio."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_held_reference_transcripts import (
    clean_hypothesis, select_hypothesis, main, target_text,
)
from src.private_voice_vault import private_root, new_private_file


class HeldReferenceTranscriptTests(unittest.TestCase):
    def test_unicode_keeps_vowel_signs_visarga_and_accents(self):
        phrase = "ॐ  शान्तिः\nशान्तिः"
        self.assertEqual(clean_hypothesis(phrase), "ॐ शान्तिः शान्तिः")
        self.assertEqual(select_hypothesis("sanskrit", ["अग्निम्"]), "अग्निम्")
        self.assertEqual(clean_hypothesis("अग्नि॑म्"), "अग्नि॑म्")

    def test_nepali_requires_two_agreeing_hypotheses(self):
        self.assertEqual(select_hypothesis("nepali", ["नमस्कार  साथी", "नमस्कार साथी"]),
                         "नमस्कार साथी")
        self.assertIsNone(select_hypothesis("nepali", ["नमस्कार साथी", "नमस्कार साथि"]))
        self.assertIsNone(select_hypothesis("nepali", ["नमस्कार", "नमस्कार नमस्कार"]))
        self.assertIsNone(select_hypothesis("nepali", ["", "नमस्कार"]))
        with self.assertRaises(ValueError):
            select_hypothesis("nepali", ["नमस्कार"])

    def test_reject_empty_mixed_script_and_controls(self):
        for text in ("", "hello", "नमस्कार hello", "नमस्कार\x00", "अ" * 2049):
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                clean_hypothesis(text)
        self.assertIsNone(select_hypothesis("sanskrit", [""]))

    def test_comparison_targets_are_existing_verified_material(self):
        sanskrit, sa_tokens = target_text("sanskrit")
        nepali, ne_tokens = target_text("nepali")
        self.assertTrue(sanskrit.strip())
        self.assertTrue(nepali.strip())
        self.assertNotEqual(sanskrit, nepali)
        self.assertEqual((sa_tokens, ne_tokens), (512, 1024))

    def test_private_hypothesis_is_held_and_never_logged_or_overwritten(self):
        # Mock only the ASR. Verify real storage and reference/profile checks.
        from scripts.prepare_held_reference_transcripts import REPO
        qualification = json.loads((REPO / "data/voice_model_qualification.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "private")
            ref = root / "references/sanskrit-candidate.wav"
            new_private_file(ref, b"synthetic test audio")
            profile = {"language": "sanskrit", "status": "candidate_not_activated",
                       "model_revision": qualification["volt"]["revision"],
                       "release_approved": False, "reference_file": ref.name,
                       "reference_sha256": hashlib.sha256(ref.read_bytes()).hexdigest()}
            new_private_file(root / "profiles/MANTRAS_SANSKRIT_MASTER.json",
                             json.dumps(profile).encode())
            args = ["program", "--root", str(root), "--language", "sanskrit"]
            stdout = io.StringIO()
            mask = os.umask(0o077)
            try:
                with patch("sys.argv", args), patch(
                    "scripts.prepare_held_reference_transcripts.recognize",
                    return_value=("अग्निम्", [{"synthetic_test_only": True}])
                ) as recognizer, contextlib.redirect_stdout(stdout):
                    main()
                    recognizer.assert_called_once_with("sanskrit", ref)
                    with self.assertRaises(FileExistsError):
                        main()
            finally:
                os.umask(mask)
            record = root / "held-output/sanskrit-reference-transcript-v1/reference-asr.json"
            report = json.loads(record.read_text())
            self.assertEqual(report["candidate"], "अग्निम्")
            self.assertEqual(report["reference_sha256"], profile["reference_sha256"])
            self.assertFalse(report["exact_reference_transcript_validated"])
            self.assertFalse(report["release_approved"])
            self.assertFalse(report["publishing_enabled"])
            self.assertEqual(record.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("अग्निम्", stdout.getvalue())
