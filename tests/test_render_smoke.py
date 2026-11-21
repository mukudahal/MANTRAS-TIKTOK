"""End-to-end codec/filter smoke test with synthetic tones, never real scripture."""
import shutil
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from src.config import Config
from src.quality import check_video
from src.video_pipeline import concat_voice, make_clip, mix_music, run

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg required for codec tests")
class RenderSmokeTests(unittest.TestCase):
    def test_audio_duck_fade_and_h264_mux(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            chant, nep, bed = (t / "chant.wav", t / "nepali.wav", t / "flute.wav")
            for path, frequency in [(chant, 220), (nep, 330), (bed, 440)]:
                run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"sine=frequency={frequency}:duration=0.7",
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", path)
            voice = t / "voice.wav"
            d = concat_voice(chant, nep, voice)
            self.assertGreater(d, 2.0)
            mastered = t / "mastered.wav"
            mix_music(voice, bed, mastered)
            still = t / "still.jpg"
            Image.new("RGB", (320, 568), "#172139").save(still)
            clip = t / "silent.mp4"
            cfg = Config(width=320, height=568, fps=10)
            make_clip(still, d, clip, cfg)
            final = t / "final.mp4"
            run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", clip, "-i", mastered, "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-t", f"{d:.3f}", final)
            report = check_video(final, cfg, minimum_seconds=2)
            self.assertTrue(report["valid"])

if __name__ == "__main__":
    unittest.main()
