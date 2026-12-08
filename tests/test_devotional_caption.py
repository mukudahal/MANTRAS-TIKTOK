import unittest
from src.devotional_caption import build_caption, validate_caption

class CaptionTests(unittest.TestCase):
    def test_valid(self):
        text = build_caption("गायत्री मन्त्रले के सिकाउँछ?", "विवेक र सत्यको मार्ग रोजौँ।",
                             "ऋग्वेद ३.६२.१०", "यस्तै ज्ञानका लागि फलो गर्नुहोस्।",
                             ["#गायत्रीमन्त्र", "#संस्कृत", "#NepaliBhakti"])
        self.assertEqual(validate_caption(text), text)
    def test_invalid(self):
        for text in ("", "English caption only #a #b #c",
                     "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#a #a #c",
                     "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#a #b"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_caption(text)
