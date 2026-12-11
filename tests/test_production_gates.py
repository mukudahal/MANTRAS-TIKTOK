import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from src.audio_qc import check as audio
from src.scripture_text_qc import check as scripture
from src.mesh_scene import draw_frame
import numpy as np


class GateTests(unittest.TestCase):
    def test_scripture_source(self):
        self.assertEqual(scripture()["gita_entries"],69)

    def test_scripture_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"data").mkdir()
            for name in ("source_text_witness.json","scripture_catalog.json","gayatri_rebuild_plan.json","verified_mantras.json"):
                shutil.copyfile(Path("data")/name,root/"data"/name)
            p=root/"data/scripture_catalog.json"
            doc=json.loads(p.read_text())
            doc["entries"][0]["sanskrit"] += "अ"
            p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,"Source text mismatch"):
                scripture(root)

    def test_audio_actual_waveforms(self):
        with tempfile.TemporaryDirectory() as tmp:
            for expr,valid in (("sine=frequency=440:sample_rate=48000",True),
                               ("anullsrc=r=48000:cl=mono",False),
                               ("aevalsrc=1:s=48000",False)):
                p=Path(tmp)/("wave-"+str(valid)+".wav")
                subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",expr,
                                "-t","5","-c:a","pcm_s16le",str(p)],check=True)
                if valid:
                    self.assertAlmostEqual(audio(p,5)["seconds"],5)
                    with self.assertRaises(ValueError):
                        audio(p,6)
                else:
                    with self.assertRaises(ValueError):
                        audio(p,5)

    def test_real_3d_geometry_changes(self):
        a,b=draw_frame(0,150),draw_frame(90,150)
        self.assertEqual(a.shape,(1920,1080,3))
        self.assertGreater(np.mean(np.abs(a.astype(float)-b.astype(float))),.1)
        self.assertGreater(a.mean(),20)
