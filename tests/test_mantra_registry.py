import unittest
from src.mantra_registry import fingerprint, select_unused

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.item = {"id": "rv_1", "sanskrit": "ॐ शान्तिः।"}

    def test_normalization_prevents_formatting_duplicates(self):
        self.assertEqual(fingerprint("ॐ शान्तिः।"), fingerprint("ॐ  शान्तिः"))

    def test_vedic_accent_marks_do_not_bypass_duplicates(self):
        self.assertEqual(fingerprint("तत्सवितुर्वरेण्यं"),
                         fingerprint("तत्स॑वितुर्वरेण्यं"))

    def test_prevents_reuse(self):
        history = [{"mantra_id": "rv_1", "fingerprint": fingerprint(self.item["sanskrit"]), "status": "published"}]
        with self.assertRaises(RuntimeError):
            select_unused([self.item], history)

    def test_unused_selection(self):
        self.assertEqual(select_unused([self.item], [])["id"], "rv_1")

if __name__ == "__main__":
    unittest.main()
