import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from src.chant_gate import audio_duration
from src.maha_v4_video import normalized_audio


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "Requires FFmpeg")
class SoundMixSmokeTests(unittest.TestCase):
    def test_two_pass_normalization_without_tempo_shift(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "original_voice.wav"
            dest = Path(folder) / "mastered_voice.wav"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "sine=frequency=221:duration=3.5",
                            "-c:a", "pcm_s16le", str(source)], check=True)
            before = audio_duration(source)
            normalized_audio(source, dest)
            after = audio_duration(dest)
            self.assertTrue(dest.is_file())
            self.assertGreater(dest.stat().st_size, 2048)
            self.assertLess(abs(after - before), 0.1, "Mastering must not slow down chanting")


if __name__ == "__main__":
    unittest.main()
