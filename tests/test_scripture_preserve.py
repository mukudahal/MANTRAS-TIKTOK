import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from src.scripture_preserve import digest, validate_text, verify

class ScripturePreserveTests(unittest.TestCase):
    def test_truncated_rejected(self):
        with self.assertRaises(ValueError):
            validate_text(b"*** START OF THE PROJECT GUTENBERG EBOOK ***" + b"x" * 2000)

    def test_offline_archive_and_tamper(self):
        raw = b"*** START OF THE PROJECT GUTENBERG EBOOK ***\n" + b"test " * 500 + b"\n*** END OF THE PROJECT GUTENBERG EBOOK ***"
        manifest = {"files": [{"source_id": "sample", "file": "sample.txt", "bytes": len(raw), "sha256": digest(raw)}], "total_bytes": len(raw)}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.zip"
            for payload in (raw, raw.replace(b"test", b"fail")):
                with ZipFile(path, "w") as z:
                    z.writestr("manifest.json", json.dumps(manifest))
                    z.writestr("sample.txt", payload)
                if payload == raw:
                    self.assertEqual(verify(path), manifest)
                else:
                    with self.assertRaisesRegex(ValueError, "Checksum"):
                        verify(path)

    def test_missing_collection_rejected(self):
        from src.scripture_preserve import validate_collection, validate_purana_files
        for name in ("anvaya_gita", "dharmicdata_samaveda", "griffith_rigveda"):
            with self.assertRaises(ValueError):
                validate_collection(name, {})
        with self.assertRaises((ValueError, KeyError)):
            validate_purana_files({})
