import unittest
from src.pilot_video import material, wrap_text
from src.scripture_text_qc import check


class VerseBatchTests(unittest.TestCase):
    def test_source_bound_batch(self):
        self.assertEqual(check()["gita_entries"],69)
        for ident in ("rigveda_3_62_10","bhagavad_gita_2_13","bhagavad_gita_2_14","bhagavad_gita_2_20"):
            row=material(ident)
            self.assertEqual(" ".join(wrap_text(row["sanskrit"]))," ".join(row["sanskrit"].split()))
            self.assertTrue(row["nepali_narration"])

    def test_unknown_rejected(self):
        with self.assertRaises(ValueError):
            material("made_up")
