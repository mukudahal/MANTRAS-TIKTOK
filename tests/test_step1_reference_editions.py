import unittest

from src.step1_reference_editions import pins, validate


class ReferenceEditionsTests(unittest.TestCase):
    def test_all_pins_are_unique(self):
        rows = pins()
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({r["id"] for r in rows}), 3)

    def test_reject_changed_bytes(self):
        for row in pins():
            with self.assertRaises(ValueError):
                validate(row, b"corrupted")
