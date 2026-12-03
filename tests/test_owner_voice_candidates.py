"""Signal selection cannot silently accept silence, clipping or unbounded cuts."""
import unittest
import hashlib
import json
from pathlib import Path
import tempfile
import numpy as np
from src.owner_voice_candidates import select_reference
from scripts.generate_owner_voice_candidates import checked_reference
from src.private_voice_vault import private_root, new_private_file


class OwnerVoiceCandidateTests(unittest.TestCase):
    def reference(self):
        rate = 24000
        pulse = 0.1 * np.sin(2 * np.pi * 180 * np.arange(rate * 2) / rate)
        return np.concatenate([np.zeros(rate // 2), pulse] * 8).astype(np.float32)

    def test_selection_uses_pause_boundaries_and_preserves_rate(self):
        clip, data = select_reference(self.reference(), 24000)
        self.assertTrue(6 <= data["duration_seconds"] <= 15)
        self.assertEqual(len(clip), round(data["duration_seconds"] * 24000))
        self.assertLessEqual(float(np.max(np.abs(clip))), 0.708)
        self.assertLess(abs(float(clip[0])), 0.001)
        self.assertLess(abs(float(clip[-1])), 0.001)

    def test_silence_nonfinite_and_wrong_rate_are_rejected(self):
        for audio, rate in [(np.zeros(24000 * 10), 24000),
                            (np.full(24000 * 10, np.nan), 24000),
                            (self.reference(), 16000)]:
            with self.assertRaises(ValueError):
                select_reference(audio, rate)

    def test_continuous_speech_is_not_arbitrarily_cut(self):
        rate = 24000
        continuous = 0.1 * np.sin(2 * np.pi * 180 * np.arange(rate * 20) / rate)
        with self.assertRaises(ValueError):
            select_reference(continuous, rate)

    def test_candidate_reference_is_bound_and_never_activated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "private")
            ref = root / "references/nepali-candidate.wav"
            new_private_file(ref, b"synthetic test reference")
            profile = root / "profiles/MANTRAS_NEPALI_MASTER.json"
            data = {"language": "nepali", "status": "candidate_not_activated",
                    "model_revision": "test-revision", "release_approved": False,
                    "reference_file": ref.name,
                    "reference_sha256": hashlib.sha256(ref.read_bytes()).hexdigest()}
            new_private_file(profile, json.dumps(data).encode())
            qualification = {"volt": {"revision": "test-revision"}}
            self.assertEqual(checked_reference(root, "nepali", qualification), ref)
            ref.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                checked_reference(root, "nepali", qualification)
            data["release_approved"] = True
            profile.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                checked_reference(root, "nepali", qualification)
