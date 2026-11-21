import unittest
from src.download_assets import fetch_asset

class AssetDownloaderTests(unittest.TestCase):
    def test_blocks_unknown_domain(self):
        registry = {"assets/test.jpg": {
            "url": "https://example.com/not-authorized.jpg", "license": "CC0"}}
        with self.assertRaises(ValueError):
            fetch_asset("assets/test.jpg", registry)
    def test_blocks_unlicensed_media(self):
        with self.assertRaises(PermissionError):
            fetch_asset("assets/test.ogg", {})
    def test_blocks_traversal(self):
        with self.assertRaises(ValueError):
            fetch_asset("../../etc/passwd", {})

if __name__ == "__main__":
    unittest.main()
