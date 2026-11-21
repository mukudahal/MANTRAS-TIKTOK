import tempfile
import unittest
from pathlib import Path
from src.ledger import read, reserve, transition

class LedgerTests(unittest.TestCase):
    def test_unique_slot_and_mantra(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "history.json"
            p.write_text("[]")
            mantra = {"id": "001", "sanskrit": "ॐ नमः।"}
            reserve(mantra, "2026-11-21:morning", p)
            with self.assertRaises(ValueError):
                reserve({"id": "002", "sanskrit": "ॐ अन्यः।"}, "2026-11-21:morning", p)
            with self.assertRaises(ValueError):
                reserve(mantra, "2026-11-21:evening", p)
            transition("2026-11-21:morning", "rendered", path=p)
            transition("2026-11-21:morning", "published", path=p)
            with self.assertRaises(ValueError):
                transition("2026-11-21:morning", "rendered", path=p)
            self.assertEqual(read(p)[0]["status"], "published")
    def test_blocks_missing_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                read(Path(tmp) / "missing.json")

if __name__ == "__main__":
    unittest.main()
