import io
import json
import unittest

from src.buffer_preflight import BufferPreflightError, EXPECTED_CHANNEL_ID, verify_channel


class BufferPreflightTests(unittest.TestCase):
    def response(self, *, channel_id=EXPECTED_CHANNEL_ID, handle="mukundapdahal",
                 service="tiktok", paused=True, timezone="America/New_York",
                 times=("07:00", "20:00"), disconnected=False):
        payload = {"data": {"channel": {"id": channel_id, "name": handle,
                                         "displayName": handle, "service": service,
                                         "isQueuePaused": paused, "timezone": timezone,
                                         "isDisconnected": disconnected, "isLocked": False,
                                         "postingSchedule": [{"day": d, "times": list(times), "paused": False}
                                                             for d in ("mon","tue","wed","thu","fri","sat","sun")]}}}
        return io.BytesIO(json.dumps(payload).encode())

    def test_reads_only_the_exact_paused_tiktok_channel(self):
        def opener(req, timeout):
            self.assertEqual(req.full_url, "https://api.buffer.com")
            self.assertEqual(timeout, 15)
            query = json.loads(req.data)["query"]
            self.assertTrue(query.startswith("query BufferChannelPreflight"))
            self.assertNotIn("mutation", query.lower())
            self.assertIn(EXPECTED_CHANNEL_ID, query)
            return self.response()

        self.assertEqual(verify_channel("test-secret", EXPECTED_CHANNEL_ID, opener=opener)["queue_paused"], True)

    def test_rejects_wrong_or_unavailable_channel(self):
        for payload in (
            self.response(handle="fpl_vortex"),
            self.response(channel_id="wrong"),
            self.response(service="instagram"),
            self.response(paused=None),
            self.response(timezone="Invalid/Timezone"),
            self.response(disconnected=True),
        ):
            with self.subTest(payload=payload.getvalue()):
                with self.assertRaises(BufferPreflightError):
                    verify_channel("test-secret", EXPECTED_CHANNEL_ID, opener=lambda req, timeout: payload)

    def test_active_new_york_queue_is_read_only_and_uses_explicit_eastern_slots(self):
        result = verify_channel("key", EXPECTED_CHANNEL_ID, opener=lambda req, timeout:
            self.response(paused=False, timezone="America/New_York", times=("06:01", "16:07")))
        self.assertFalse(result["queue_paused"])
        self.assertFalse(result["publishing_enabled"])
        self.assertEqual(result["timezone"], "America/New_York")
        self.assertEqual(result["schedule_timezone"], "America/New_York")
        self.assertEqual(result["schedule_mode"], "customScheduled")
        self.assertEqual(result["posting_times"], ["07:00", "20:00"])

    def test_rejects_graphql_errors_without_echoing_them(self):
        secret = "do-not-print-this"
        payload = {"errors": [{"message": secret}]}
        with self.assertRaises(BufferPreflightError) as caught:
            verify_channel(secret, EXPECTED_CHANNEL_ID, opener=lambda req, timeout: io.BytesIO(json.dumps(payload).encode()))
        self.assertNotIn(secret, str(caught.exception))

        with self.assertRaises(BufferPreflightError):
            verify_channel(secret, EXPECTED_CHANNEL_ID, opener=lambda req, timeout: io.BytesIO(b'{"data":null}'))

    def test_account_mismatch_and_safe_error_code(self):
        replies = iter([
            {"errors": [{"message": "private-secret", "extensions": {"code": "NOT_FOUND"}}]},
            {"data": {"account": {"organizations": [{"id": "other"}]}}},
        ])
        with self.assertRaises(BufferPreflightError) as caught:
            verify_channel("private-secret", EXPECTED_CHANNEL_ID,
                           opener=lambda req, timeout: io.BytesIO(json.dumps(next(replies)).encode()))
        self.assertIn("NOT_FOUND", str(caught.exception))
        self.assertIn("cannot see the verified mantra organization", str(caught.exception))
        self.assertNotIn("private-secret", str(caught.exception))

    def test_exact_organization_fallback_keeps_all_safety_checks(self):
        channel = json.load(self.response())["data"]["channel"]
        for paused in (True, False):
            channel["isQueuePaused"] = paused
            replies = iter([
                {"errors": [{"extensions": {"code": "NOT_FOUND"}}]},
                {"data": {"account": {"organizations": [{"id": "676b949ec7e5d2b8f8351852"}]}}},
                {"data": {"channels": [{"id": "wrong"}, channel]}},
            ])
            def opener(req, timeout):
                self.assertNotIn("mutation", json.loads(req.data)["query"].lower())
                return io.BytesIO(json.dumps(next(replies)).encode())
            result = verify_channel("key", EXPECTED_CHANNEL_ID, opener=opener)
            self.assertFalse(result["publishing_enabled"])
            self.assertEqual(result["queue_paused"], paused)

    def test_rejects_wrong_configured_id_before_network(self):
        for channel_id in ("", "fpl-channel"):
            with self.assertRaises(BufferPreflightError):
                verify_channel("test-secret", channel_id, opener=lambda req, timeout: self.fail("network called"))

    def test_requires_key_before_network_request(self):
        with self.assertRaises(BufferPreflightError):
            verify_channel(" ", EXPECTED_CHANNEL_ID, opener=lambda req, timeout: self.fail("network called"))


if __name__ == "__main__":
    unittest.main()
