import io
import json
import unittest

from src.buffer_preflight import BufferPreflightError, EXPECTED_CHANNEL_ID, verify_channel


class BufferPreflightTests(unittest.TestCase):
    def response(self, *, channel_id=EXPECTED_CHANNEL_ID, handle="mukundapdahal",
                 service="tiktok", paused=True):
        payload = {"data": {"channel": {"id": channel_id, "name": handle,
                                         "displayName": handle, "service": service,
                                         "isQueuePaused": paused}}}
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

        self.assertEqual(verify_channel("test-secret", opener=opener)["queue_paused"], True)

    def test_rejects_wrong_or_unpaused_channel(self):
        for payload in (
            self.response(handle="fpl_vortex"),
            self.response(channel_id="wrong"),
            self.response(service="instagram"),
            self.response(paused=False),
        ):
            with self.subTest(payload=payload.getvalue()):
                with self.assertRaises(BufferPreflightError):
                    verify_channel("test-secret", opener=lambda req, timeout: payload)

    def test_rejects_graphql_errors_without_echoing_them(self):
        secret = "do-not-print-this"
        payload = {"errors": [{"message": secret}]}
        with self.assertRaises(BufferPreflightError) as caught:
            verify_channel(secret, opener=lambda req, timeout: io.BytesIO(json.dumps(payload).encode()))
        self.assertNotIn(secret, str(caught.exception))

        with self.assertRaises(BufferPreflightError):
            verify_channel(secret, opener=lambda req, timeout: io.BytesIO(b'{"data":null}'))

    def test_requires_key_before_network_request(self):
        with self.assertRaises(BufferPreflightError):
            verify_channel(" ", opener=lambda req, timeout: self.fail("network called"))


if __name__ == "__main__":
    unittest.main()
