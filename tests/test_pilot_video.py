from pathlib import Path
import tempfile
import unittest
import wave
from src.pilot_video import combine, sentences, wrap_text, source_gain
from src.mesh_scene import draw_frame
import numpy as np


class PilotVideoTests(unittest.TestCase):
    def test_exact_caption_wrapping(self):
        original="यसको भावार्थ हो—हामी सविता देवताको वरण गर्न योग्य दिव्य तेजको ध्यान गर्छौँ।"
        self.assertEqual(" ".join(wrap_text(original)),original)
        self.assertEqual(sentences("पहिलो वाक्य। दोस्रो वाक्य।"),["पहिलो वाक्य।","दोस्रो वाक्य।"])

    def test_frame_padding_preserves_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"audio.wav"
            source=bytes([1,2])*1601
            self.assertEqual(combine([source],out),2)
            with wave.open(str(out),"rb") as f:
                self.assertEqual(f.getnframes(),3200)
                data=f.readframes(3200)
            self.assertEqual(data[:len(source)],source)
            self.assertEqual(data[len(source):],bytes(3198))

    def test_codec_overshoot_is_attenuated_but_clipped_pcm_rejected(self):
        x=np.full(10000,.05,dtype=np.float32)
        x[50]=1.04
        gain,metrics=source_gain(x,lossy=True)
        self.assertLess(gain,1)
        self.assertLess(metrics["source_peak"]*gain,.851)
        with self.assertRaisesRegex(ValueError,"clipping"):
            source_gain(x,lossy=False)
        x[51:55]=1.04
        with self.assertRaisesRegex(ValueError,"clipping"):
            source_gain(x,lossy=True)

    def test_articulated_scene(self):
        a=draw_frame(10,1500,sage=True)
        b=draw_frame(50,1500,sage=True)
        self.assertGreater(np.mean(np.abs(a.astype(float)-b.astype(float))),.1)
