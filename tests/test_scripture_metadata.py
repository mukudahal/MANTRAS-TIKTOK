import ast
import unittest
from pathlib import Path

class MantraDisplayTests(unittest.TestCase):
    def test_single_canonical_metadata_gayatri(self):
        source=Path("src/cinematic_pilot.py").read_text(encoding="utf-8")
        tree=ast.parse(source)
        declaration=next(n for n in tree.body if isinstance(n,ast.Assign) and any(
            isinstance(x,ast.Name) and x.id=="CURRENT_MANTRA" for x in n.targets))
        m=ast.literal_eval(declaration.value)
        self.assertEqual(m["title"],"गायत्री मन्त्र")
        self.assertEqual(m["reference"],"ऋग्वेद ३.६२.१०")
        self.assertIn('MANTRA = CURRENT_MANTRA["sanskrit"]',source)

    def test_maha_canonical_metadata(self):
        source=Path("src/maha_original.py").read_text(encoding="utf-8")
        self.assertIn('"title": "महामृत्युञ्जय मन्त्र"',source)
        self.assertIn('"reference": "ऋग्वेद ७.५९.१२"',source)
        self.assertIn('base.MANTRA = base.CURRENT_MANTRA["sanskrit"]',source)

    def test_no_large_glass_card_or_wrong_reference(self):
        source=Path("src/cinematic_pilot.py").read_text(encoding="utf-8")
        self.assertNotIn('d.rounded_rectangle((75, 580',source)
        self.assertNotIn('"ऋग्वेद  •  ३.६२.१०"',source)
        self.assertNotIn('VEDIC WISDOM   •',source)

if __name__=="__main__":
    unittest.main()
