import json
from pathlib import Path
import tempfile
import unittest

from src.stage1_scan_verify import digest, verify_pin, INDEX, restore_parts


class ScanVerifyTests(unittest.TestCase):
    def test_actual_pinned_inventory(self):
        idx = json.loads(INDEX.read_text(encoding="utf-8"))
        self.assertEqual(len(idx["scans"]), 2)
        self.assertEqual(idx["files"], 6)
        self.assertFalse(idx["stage_complete"])

    def test_pin_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test"
            p.write_bytes(b"test")
            row = {"bytes": 4, "sha256": digest(p)}
            verify_pin(p, row)
            p.write_bytes(b"fail")
            with self.assertRaises(ValueError):
                verify_pin(p, row)

    def test_restore_never_removes_existing_file(self):
        idx = json.loads(INDEX.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "parts.json").write_text(json.dumps({"archive": idx["archive"], "parts": [{}, {}]}))
            out = root / "existing.zip"
            out.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                restore_parts(root, out)
            self.assertEqual(out.read_bytes(), b"keep")
