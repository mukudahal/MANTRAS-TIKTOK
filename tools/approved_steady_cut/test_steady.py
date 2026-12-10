from pathlib import Path
import tempfile
import unittest
import numpy as np
from audio_v4 import checksum
from render_steady import dereverb, verify_assets, write_verified

class Steady(unittest.TestCase):
    def test_approved_copy_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"approved.mp4";dest=root/"local.mp4"
            source.write_bytes(b"known approved bytes")
            write_verified(source,dest,checksum(source))
            self.assertEqual(source.read_bytes(),dest.read_bytes())

    def test_wrong_cut_not_delivered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"wrong.mp4";dest=root/"local.mp4"
            source.write_bytes(b"other cut")
            with self.assertRaisesRegex(ValueError,"Changed approved input"):
                write_verified(source,dest,"0"*64)
            self.assertFalse(dest.exists())

    def test_existing_cut_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"approved.mp4";dest=root/"local.mp4"
            source.write_bytes(b"approved");dest.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                write_verified(source,dest,checksum(source))
            self.assertEqual(dest.read_bytes(),b"existing")

    def test_modified_scene_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"art").mkdir()
            (root/"art"/"episode.json").write_bytes(b"new scene")
            with self.assertRaisesRegex(ValueError,"Changed approved input"):
                verify_assets(root,{"sha256":{},"art_sha256":{"episode.json":"0"*64}})

    def test_dereverb_has_no_retiming(self):
        rng=np.random.default_rng(12)
        x=.02*rng.standard_normal(48000)
        x[2880:]+=.21*x[:-2880]
        result=dereverb(x)
        self.assertEqual(len(result),len(x))
        self.assertTrue(np.isfinite(result).all())
        self.assertGreater(np.corrcoef(result,x)[0,1],.9)

if __name__=="__main__":
    unittest.main()
