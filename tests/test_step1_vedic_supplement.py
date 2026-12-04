import unittest
from src.step1_vedic_supplement import blob, check, load


class SupplementTests(unittest.TestCase):
    def test_pins(self):
        cfg = load()
        for group, count in cfg["groups"].items():
            self.assertEqual(sum(r["path"].startswith("dcs/data/conllu/files/" + group + "/") for r in cfg["files"]), count)

    def test_reject_corruption(self):
        raw = b"1\ttest\n"
        row = {"path": "test.conllu", "bytes": len(raw), "git_blob_sha1": blob(raw)}
        check(row, raw)
        with self.assertRaises(ValueError):
            check(row, b"corrupt")
