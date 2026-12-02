import json
import tempfile
import unittest
from pathlib import Path

from src.config import ROOT
from src.scripture_catalog import CATALOG, load_catalog, require_morning_entry


class ScriptureCatalogTests(unittest.TestCase):
    def test_seed_inventory_has_sixty_eligible_texts_and_separate_holds(self):
        entries = load_catalog()
        morning = [e for e in entries.values() if e["kind"] != "story"]
        self.assertGreaterEqual(sum(e["doctrinal_review"] != "pending" for e in morning), 60)
        self.assertTrue(all(e["verification_status"] == "verified" for e in morning))
        self.assertTrue(all("chant_file" not in e for e in morning))
        self.assertEqual(entries["bhagavad_gita_2_47"]["reference"], "2.47")
        with self.assertRaises(PermissionError):
            require_morning_entry(entries["bhagavad_gita_3_35"])

    def test_alternate_id_and_decimal_script_cannot_repeat_passage(self):
        original = json.loads((ROOT / CATALOG).read_text(encoding="utf-8"))
        first, second = original["entries"][:2]
        original["entries"] = [first, dict(second, reference="२.१३")]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / CATALOG
            target.parent.mkdir()
            target.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate source passage"):
                load_catalog(Path(tmp))

    def test_story_record_requires_retelling_label_and_cannot_enter_morning(self):
        original = json.loads((ROOT / CATALOG).read_text(encoding="utf-8"))
        fields = ("id", "source_id", "reference", "title", "category", "nepali_explanation",
                  "scripture_evidence", "verification_status", "doctrinal_review")
        story = {field: original["entries"][0][field] for field in fields}
        story["kind"] = "story"
        original["entries"] = [story]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CATALOG
            target.parent.mkdir()
            target.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "original retelling"):
                load_catalog(root)
            story["original_retelling"] = True
            target.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "verified mantra or shloka"):
                require_morning_entry(load_catalog(root)[story["id"]])
