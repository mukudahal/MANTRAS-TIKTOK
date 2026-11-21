import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.tiktok_api import TikTokPublisher

class TikTokTests(unittest.TestCase):
    def test_requires_token(self):
        with self.assertRaises(ValueError):
            TikTokPublisher("")

    def test_rejects_non_audited_public_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "video.mp4"
            video.write_bytes(b"x" * 2048)
            api = TikTokPublisher("fake-token")
            api.creator_info = lambda: {
                "privacy_level_options": ["PUBLIC_TO_EVERYONE", "SELF_ONLY"],
                "max_video_post_duration_sec": 600
            }
            with patch.dict(os.environ, {"TIKTOK_APP_AUDITED": "false"}):
                with self.assertRaises(PermissionError):
                    api.initialize(video, "Sample #mantra", "PUBLIC_TO_EVERYONE")

    def test_blocks_foreign_upload_host(self):
        api = TikTokPublisher("test")
        with self.assertRaises(ValueError):
            api.upload(Path("does-not-exist.mp4"), "http://example.com/steal")

    def test_creator_info_endpoint(self):
        api = TikTokPublisher("example")
        response = MagicMock()
        response.json.return_value = {
            "error": {"code": "ok"},
            "data": {"privacy_level_options": ["SELF_ONLY"]}}
        response.raise_for_status.return_value = None
        api.session.post = MagicMock(return_value=response)
        self.assertEqual(api.creator_info()["privacy_level_options"], ["SELF_ONLY"])

if __name__ == "__main__":
    unittest.main()
