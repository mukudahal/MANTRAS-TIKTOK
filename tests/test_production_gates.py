import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from src.audio_qc import check as audio
from src.scripture_text_qc import check as scripture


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

    def test_rejected_pilot_cannot_return_as_production(self):
        for name in ("src/mesh_scene.py", "src/pilot_video.py",
                     ".github/workflows/verse-batch.yml",
                     ".github/workflows/buffer-draft-batch.yml",
                     ".github/workflows/daily-verse-production.yml"):
            self.assertFalse(Path(name).exists(), name)
        lock = json.loads(Path("tools/approved_steady_cut/approved_steady.lock.json").read_text())
        self.assertEqual(lock["approved_sha256"], "89d170220bece002ee61649a3e14a0ef49c6fac5bf276991863637797acf0642")
        release = json.loads(Path("data/production_style_v2.json").read_text())["release"]
        self.assertIs(release["enabled"], False)
        self.assertIs(release["owner_authorized_auto_publish"], True)
        self.assertIn("Technical release held", release["reason"])
