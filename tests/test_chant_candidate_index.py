import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ChantCandidateIndexTests(unittest.TestCase):
    def test_all_candidates_are_held_and_map_to_eligible_unique_catalog_ids(self):
        data = ROOT / "data"
        rows = json.loads((data / "chant_candidate_index.json").read_text(encoding="utf-8"))
        catalog = {r["id"]: r for r in json.loads((data / "scripture_catalog.json").read_text(encoding="utf-8"))["entries"]}
        ids = [r["scripture_id"] for r in rows["entries"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(rows["status"], "held")
        for row in rows["entries"]:
            with self.subTest(id=row["scripture_id"]):
                self.assertEqual(row["status"], "held")
                self.assertEqual(catalog[row["scripture_id"]]["verification_status"], "verified")
                self.assertEqual(catalog[row["scripture_id"]]["doctrinal_review"], "not_required")
                self.assertTrue(row["source"].startswith("https://commons.wikimedia.org/wiki/File:"))
                self.assertNotIn("sha256", row)
                self.assertNotIn("release_approved_by", row)
