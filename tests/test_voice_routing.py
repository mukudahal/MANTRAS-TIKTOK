import unittest
from src.voice_routing import CLOUD_BLOCKS, PROVIDER_ORDER, choose_preview_backend


class VoiceRoutingTests(unittest.TestCase):
    def test_offline_selected_with_cloud_disabled(self):
        self.assertEqual(choose_preview_backend(True), "offline_vits")
        self.assertEqual(set(CLOUD_BLOCKS), set(PROVIDER_ORDER[:-1]))

    def test_no_paid_or_unverified_fallback_when_offline_unavailable(self):
        for state in (False, None, 1, "true"):
            with self.subTest(state=state), self.assertRaisesRegex(RuntimeError, "no paid"):
                choose_preview_backend(state)
