import tempfile
from pathlib import Path
import unittest
from copy import deepcopy

from src.cinematic_assembly import sha
from src.production_shots import validate_manifest, frame_count

class ShotManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.material = {"key":"verse_sample","slot":"morning","canonical_text":"test",
                         "script_sha256":"script","beats":[{"id":"chant"},{"id":"meaning"}]}
        shots = []
        for i in range(8):
            p = self.root / f"{i}.mp4"
            p.write_bytes(str(i).encode())
            shots.append(dict(file=p.name, frames=120, beat="chant" if i<4 else "meaning",
                              sha256=sha(p), source_kind="rigged_motion", matches_beat=True,
                              style_continuity=True, usage_rights=True))
        a = self.root / "audio.wav"
        a.write_bytes(b"fixture")
        self.manifest = {"editorial_key":"verse_sample","script_sha256":"script",
                         "scene_reviewer":"test only","shots":shots,"audio":a.name,"audio_sha256":sha(a)}

    def probe(self, p):
        return {"streams":[dict(codec_type="video",width=2160,height=3840,
            avg_frame_rate="30/1",r_frame_rate="30/1",codec_name="h264",
            pix_fmt="yuv420p",nb_frames="120")]}

    def validate(self, m):
        return validate_manifest(self.root,m,self.material,probe_media=self.probe)

    def test_valid_manifest(self):
        self.assertEqual(self.validate(self.manifest)[2], 960)

    def test_reject_bad_shot_counts_hashes_and_timing(self):
        for kind in ("count","duplicate","wrong_hash","wrong_frames","still","wrong_script","traversal"):
            m = deepcopy(self.manifest)
            if kind=="count": m["shots"].pop()
            elif kind=="duplicate": m["shots"][1]["sha256"]=m["shots"][0]["sha256"]
            elif kind=="wrong_hash": m["shots"][0]["sha256"]="f"*64
            elif kind=="wrong_frames": m["shots"][0]["frames"]=119
            elif kind=="still": m["shots"][0]["source_kind"]="still"
            elif kind=="wrong_script": m["script_sha256"]="other"
            elif kind=="traversal": m["shots"][0]["file"]="../outside.mp4"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.validate(m)

    def test_reject_wrong_resolution(self):
        bad = self.probe(None)
        bad["streams"][0]["width"]=1080
        with self.assertRaisesRegex(ValueError,"native 4K"):
            frame_count(None,probe_media=lambda p:bad)

    def test_reject_audio_changed(self):
        (self.root/"audio.wav").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"Soundtrack bytes"):
            self.validate(self.manifest)
