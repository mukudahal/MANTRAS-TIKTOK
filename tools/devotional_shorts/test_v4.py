import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from audio_v4 import BOUNCES, RATE, checksum, remove_bansuri_bounces, mix
from cinema_v4 import CHECKS, shot_gate, render

class V4(unittest.TestCase):
    def test_inverse_delays(self):
        t=np.arange(RATE*3)/RATE
        env=np.minimum(t/1.1,1)*np.clip((3-t)/3.8,0,1)
        dry=np.stack([.02*np.sin(2*np.pi*233*t),.01*np.cos(2*np.pi*256*t)],axis=1)
        dry[t<.12]=0
        wet=dry.copy()
        for sec,gain in BOUNCES:
            n=round(sec*RATE);wet[n:]+=gain*wet[:-n,::-1]
        restored=remove_bansuri_bounces(wet*env[:,None])
        np.testing.assert_allclose(restored,dry*env[:,None],atol=5e-6)

    def test_source_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"Sanskrit.wav").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"Not the approved source"):
                mix(root,root/"out",{"duration":68,"sha256":{"Sanskrit.wav":"0"*64}})
            self.assertFalse((root/"out").exists())

    def test_still_derivatives_and_unreviewed_fail(self):
        for kind in ("image_warp","slideshow","2d_zoom","static_image","digital_flame"):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,"still"):
                shot_gate(Path("."),{"source_kind":kind},24,(540,960),set())
        with self.assertRaisesRegex(ValueError,"review"):
            shot_gate(Path("."),{"id":1,"source_kind":"rigged_3d","reviewer":"reviewer"},24,(540,960),set())

    def test_reject_10fps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"clip.mp4";p.write_bytes(b"test")
            shot={"id":1,"from":0,"to":1,"source_kind":"generated_video","clip":p.name,
                  "sha256":checksum(p),"reviewer":"test","review":dict.fromkeys(CHECKS,True)}
            info={"avg_frame_rate":"10/1","r_frame_rate":"10/1","nb_read_frames":"10","width":540,"height":960}
            with patch("cinema_v4.probe",return_value=info),self.assertRaisesRegex(ValueError,"native"):
                shot_gate(root,shot,24,(540,960),set())

    def test_final_requires_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=root/"plan.json";m.write_text("{}")
            with self.assertRaisesRegex(ValueError,"approval"):
                render(m,root,root,{},final=True)

class RecoveredReview(unittest.TestCase):
    def test_final_never_accepts_recovered_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaisesRegex(ValueError,"review-only"):
                render(root/"plan.json",root,root,{},final=True,recovered_master=True)

    def test_missing_private_audio_fails_without_output(self):
        from recovered_audio import recover
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaisesRegex(ValueError,"Missing or changed"):
                recover(root,root/"out",{"duration":68,"sha256":{
                    "Narration.wav":"0"*64,"approved.srt":"1"*64}})
            self.assertFalse((root/"out").exists())

    def test_recovered_duration_is_episode_specific(self):
        from recovered_audio import recover
        with self.assertRaisesRegex(ValueError,"specific to Gita"):
            recover(Path("."),Path("."),{"duration":67})

if __name__=="__main__":unittest.main()
