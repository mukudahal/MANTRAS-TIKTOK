import tempfile
import unittest
from pathlib import Path
from scripts.compare_audio_candidates import pinned_kala_download


class PinnedAudioCandidateTests(unittest.TestCase):
    def test_only_verified_local_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            filename = "real_nepali_v02_kala.fp32.onnx"
            (root / filename).write_bytes(b"fixture")
            repo = "ampixa/real-nepali-v0.2-kala"
            self.assertEqual(pinned_kala_download(root, repo, filename), str(root / filename))
            self.assertEqual(pinned_kala_download(root, repo), str(root))
            for bad_repo, bad_file in (("wrong/repo", filename), (repo, "../config.json"),
                                       (repo, "config.json"), (repo, "checkpoint.ckpt")):
                with self.assertRaises(RuntimeError):
                    pinned_kala_download(root, bad_repo, bad_file)
