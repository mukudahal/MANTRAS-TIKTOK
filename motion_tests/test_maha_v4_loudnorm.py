import json
import re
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


    def test_music_and_sfx_mix_keep_the_full_voice(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            voice, music, sfx, dest = [root / f"{name}.wav" for name in ("voice", "bed", "sfx", "out")]
            for path, frequency, duration in [(voice, 220, 4), (music, 330, 2), (sfx, 440, 5)]:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                                "-i", f"sine=frequency={frequency}:duration={duration}",
                                str(path)], check=True)
            normalized_audio(voice, dest, music_path=music, sfx_path=sfx)
            self.assertAlmostEqual(audio_duration(dest), 4, delta=0.05)
            stats = subprocess.run(
                ["ffmpeg", "-nostats", "-i", str(dest), "-af", "loudnorm=print_format=json",
                 "-f", "null", "-"], capture_output=True, text=True, check=True,
            )
            measured = json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}', stats.stderr)[-1])
            self.assertAlmostEqual(float(measured["input_i"]), -14, delta=1.0)
            self.assertLessEqual(float(measured["input_tp"]), -1.0)


if __name__ == "__main__":
    unittest.main()
