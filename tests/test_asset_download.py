import unittest
from src.download_assets import fetch_asset

class AssetDownloaderTests(unittest.TestCase):
    def test_rejects_retired_background_even_with_license(self):
        path = "assets/backgrounds/himalaya_sunrise.jpg"
        registry = {path: {"url": "https://upload.wikimedia.org/wikipedia/commons/9/9f/Himalaya_sunrise.jpg", "license": "CC0"}}
        with self.assertRaisesRegex(PermissionError, "Retired graphic"):
            fetch_asset(path, registry)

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
