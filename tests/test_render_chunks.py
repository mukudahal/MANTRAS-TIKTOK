import tempfile
import unittest
from pathlib import Path
from PIL import Image
from src.render_chunks import frame_chunks, resume, digest, write_checkpoint


class RenderChunksTests(unittest.TestCase):
    def test_plan_exact_frames(self):
        self.assertEqual(frame_chunks(1,5,2),[[1,2],[3,4],[5]])
        for args in [(0,5,2),(1,5401,2),(1,5,0),(True,5,2)]:
            with self.assertRaises(ValueError):
                frame_chunks(*args)

    def test_resume_checks_hash_dimensions_and_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            frame=root/"frame-0001.png"
            data,missing=resume(root,"scene-a",[1,2])
            self.assertEqual(missing,[1,2])
            Image.new("RGB",(1080,1920)).save(frame)
            data["frames"]["1"]=digest(frame)
            write_checkpoint(root/"checkpoint.json",data)
            self.assertEqual(resume(root,"scene-a",[1,2])[1],[2])
            frame.write_bytes(b"corrupt")
            self.assertEqual(resume(root,"scene-a",[1,2])[1],[1,2])
            Image.new("RGB",(1080,1920)).save(frame)
            data["frames"]["1"]=digest(frame)
            write_checkpoint(root/"checkpoint.json",data)
            self.assertEqual(resume(root,"scene-b",[1,2])[1],[1,2])
