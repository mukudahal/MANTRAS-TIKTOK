import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from scripts.verified_video_release import IDS, prepare


class VideoReleaseTests(unittest.TestCase):
    def test_exact_assets_and_tamper_rejection(self):
        run = dict(id=48811879272, head_sha="d41580c21ba41d6fb029a86c9b5589948fd2a90d",
                   head_branch="main", event="push", conclusion="success",
                   repository={"full_name":"mukudahal/MANTRAS-TIKTOK"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = {}
            for ident in IDS:
                folder = root / ("approved-" + ident)
                folder.mkdir()
                data = ident.encode()
                digest = hashlib.sha256(data).hexdigest()
                (folder / "pilot.mp4").write_bytes(data)
                (folder / "report.json").write_text(json.dumps(dict(content_id=ident,
                    status="TECHNICAL_GATES_PASSED", sha256=digest)))
                ledger[ident] = dict(sha256=digest, state="draft", post_id=ident)
            prepare(run,root,ledger,root/"release")
            self.assertEqual(len(list((root/"release").glob("*.mp4"))),4)
            (root/("approved-"+IDS[0])/"pilot.mp4").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                prepare(run,root,ledger,root/"bad")
            with self.assertRaises(ValueError):
                prepare({**run,"head_branch":"other"},root,ledger,root/"untrusted")
