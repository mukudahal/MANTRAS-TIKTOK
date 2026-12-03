import unittest
from src.voice_routing import CLOUD_BLOCKS, PROVIDER_ORDER, choose_preview_backend, preview_routing_report


class VoiceRoutingTests(unittest.TestCase):
    def test_generic_offline_blocked_with_cloud_disabled(self):
        with self.assertRaisesRegex(RuntimeError, "Owner-only"):
            choose_preview_backend(True)
        self.assertEqual(set(CLOUD_BLOCKS), set(PROVIDER_ORDER[:-1]))

    def test_no_paid_or_unverified_fallback_when_offline_unavailable(self):
        for state in (False, None, 1, "true"):
            with self.subTest(state=state), self.assertRaisesRegex(RuntimeError, "No paid"):
                choose_preview_backend(state)

    def test_reports_order_and_blocked_cloud_fallbacks(self):
        for state in (True, False):
            report = preview_routing_report(state)
            self.assertEqual(tuple(row["provider"] for row in report), PROVIDER_ORDER)
            self.assertEqual([row["decision"] for row in report[:2]], ["skipped", "skipped"])
            self.assertEqual(report[-1]["decision"], "blocked")
