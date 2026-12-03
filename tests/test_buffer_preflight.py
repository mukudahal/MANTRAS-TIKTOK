import io
import json
import unittest

from src.buffer_preflight import BufferPreflightError, EXPECTED_CHANNEL_ID, verify_channel


class BufferPreflightTests(unittest.TestCase):
    def response(self, *, channel_id=EXPECTED_CHANNEL_ID, handle="mukundapdahal",
                 service="tiktok", paused=True, timezone="Asia/Kathmandu",
                 times=("06:00", "19:00"), disconnected=False):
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

    def test_rejects_wrong_or_unpaused_channel(self):
        for payload in (
            self.response(handle="fpl_vortex"),
            self.response(channel_id="wrong"),
            self.response(service="instagram"),
            self.response(paused=False),
            self.response(times=("06:00", "18:00")),
            self.response(timezone="America/New_York"),
            self.response(disconnected=True),
        ):
            with self.subTest(payload=payload.getvalue()):
                with self.assertRaises(BufferPreflightError):
                    verify_channel("test-secret", EXPECTED_CHANNEL_ID, opener=lambda req, timeout: payload)

    def test_rejects_graphql_errors_without_echoing_them(self):
        secret = "do-not-print-this"
        payload = {"errors": [{"message": secret}]}
        with self.assertRaises(BufferPreflightError) as caught:
            verify_channel(secret, EXPECTED_CHANNEL_ID, opener=lambda req, timeout: io.BytesIO(json.dumps(payload).encode()))
        self.assertNotIn(secret, str(caught.exception))

        with self.assertRaises(BufferPreflightError):
            verify_channel(secret, EXPECTED_CHANNEL_ID, opener=lambda req, timeout: io.BytesIO(b'{"data":null}'))

    def test_rejects_wrong_configured_id_before_network(self):
        for channel_id in ("", "fpl-channel"):
            with self.assertRaises(BufferPreflightError):
                verify_channel("test-secret", channel_id, opener=lambda req, timeout: self.fail("network called"))

    def test_requires_key_before_network_request(self):
        with self.assertRaises(BufferPreflightError):
            verify_channel(" ", EXPECTED_CHANNEL_ID, opener=lambda req, timeout: self.fail("network called"))


if __name__ == "__main__":
    unittest.main()
