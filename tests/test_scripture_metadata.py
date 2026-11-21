import unittest
from src import cinematic_pilot

class MantraDisplayTests(unittest.TestCase):
    def test_gayatri_display_uses_single_source_of_truth(self):
        m=cinematic_pilot.CURRENT_MANTRA
        self.assertEqual(cinematic_pilot.MANTRA,m["sanskrit"])
        self.assertEqual(m["title"],"गायत्री मन्त्र")
        self.assertEqual(m["reference"],"ऋग्वेद ३.६२.१०")
    def test_maha_canonical_metadata_is_explicit(self):
        from pathlib import Path
        content=Path("src/maha_original.py").read_text(encoding="utf-8")
        self.assertIn('"title": "महामृत्युञ्जय मन्त्र"',content)
        self.assertIn('"reference": "ऋग्वेद ७.५९.१२"',content)
    def test_no_large_glass_card_or_wrong_hardcoded_title(self):
        from pathlib import Path
        source=Path("src/cinematic_pilot.py").read_text(encoding="utf-8")
        self.assertNotIn('d.rounded_rectangle((75, 580',source)
        self.assertNotIn('"ऋग्वेद  •  ३.६२.१०"',source)
        self.assertNotIn('VEDIC WISDOM   •',source)

if __name__ == "__main__":
    unittest.main()
