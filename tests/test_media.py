import unittest
from src.media import validate_asset

class MediaTests(unittest.TestCase):
    def test_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            validate_asset("../secret.txt", {})
    def test_rejects_unapproved_asset(self):
        with self.assertRaises(FileNotFoundError):
            validate_asset("assets/does-not-exist.jpg", {})
if __name__ == "__main__":
    unittest.main()
