import unittest
from unittest.mock import Mock
from src.premium_youtube_preflight import verify_channel

CHANNEL = "UC" + "a" * 22

class ChannelTests(unittest.TestCase):
    def api(self, items, **extra):
        api = Mock()
        api.channels.return_value.list.return_value.execute.return_value = {"items": items, **extra}
        return api

    def test_matching(self):
        api = self.api([{"id": CHANNEL}])
        self.assertEqual(verify_channel(api, CHANNEL)["uploads_attempted"], 0)
        api.channels.return_value.list.assert_called_once_with(part="id,snippet", mine=True)
        api.videos.assert_not_called()

    def test_wrong_account(self):
        with self.assertRaises(ValueError):
            verify_channel(self.api([{"id": "UC" + "b"*22}]), CHANNEL)

    def test_missing_identity(self):
        api = self.api([])
        with self.assertRaises(ValueError):
            verify_channel(api, "")
        api.channels.assert_not_called()

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            verify_channel(self.api([{"id": CHANNEL}], nextPageToken="more"), CHANNEL)

    def test_empty(self):
        with self.assertRaises(ValueError):
            verify_channel(self.api([]), CHANNEL)
