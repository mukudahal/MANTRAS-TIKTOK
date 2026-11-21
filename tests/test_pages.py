import unittest
from unittest.mock import patch
from src.video_pipeline import split_pages
from src.quality import check_video

class FakeFont:
    def getlength(self, text):
        return len(text) * 10

class PageTests(unittest.TestCase):
    def test_preserves_every_word(self):
        text = "ॐ नमो भगवते वासुदेवाय " * 42
        pages = split_pages(text, FakeFont(), max_width=100, max_lines=3)
        self.assertGreater(len(pages), 3)
        self.assertEqual(" ".join(" ".join(p.splitlines()) for p in pages).split(), text.split())
    def test_no_empty(self):
        with self.assertRaises(ValueError):
            split_pages(" ", FakeFont())

if __name__ == "__main__":
    unittest.main()
