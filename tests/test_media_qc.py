"""Exercise the actual FFmpeg/ffprobe executables, not mocked metadata."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from src.media_qc import inspect


class MediaQCTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name) / "fixture.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
                        "-i", "testsrc2=size=1080x1920:rate=30", "-f", "lavfi",
                        "-i", "sine=frequency=440:sample_rate=48000", "-t", "5",
                        "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.path)],
                       check=True, timeout=120)

    def test_valid_fixture(self):
        result = inspect(self.path, "smoke", 5)
        self.assertEqual(result["frames"], 150)
        self.assertTrue(result["decode_passed"])

    def test_wrong_profile_and_duration(self):
        with self.assertRaisesRegex(ValueError, "format"):
            inspect(self.path, "morning")
        with self.assertRaisesRegex(ValueError, "Duration"):
            inspect(self.path, "smoke", 6)

    def test_missing_audio_and_truncated_container(self):
        silent = self.path.with_name("silent.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(self.path),
                        "-c:v", "copy", "-an", str(silent)], check=True, timeout=30)
        with self.assertRaisesRegex(ValueError, "audio stream"):
            inspect(silent, "smoke")
        bad = self.path.with_name("bad.mp4")
        bad.write_bytes(self.path.read_bytes()[:1024])
        with self.assertRaises(subprocess.CalledProcessError):
            inspect(bad, "smoke")
