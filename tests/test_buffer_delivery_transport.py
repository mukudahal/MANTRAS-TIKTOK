import hashlib
import io
import json
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from src.buffer_delivery_transport import upload_video, create_scheduled_post, DeliveryUncertain
from src.buffer_preflight import EXPECTED_CHANNEL_ID

ASSET = "a" * 24
POST = "b" * 24
CAPTION = "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#गायत्रीमन्त्र #संस्कृत #NepaliBhakti"

class Reply(io.BytesIO):
    def __init__(self, payload, status):
        super().__init__(json.dumps(payload).encode())
        self.status = status

class BufferTransportTests(unittest.TestCase):
    def test_upload_exact_digest_and_ready_response(self):
        content = b"mock-only-video-bytes"
        digest = hashlib.sha256(content).hexdigest()
        def opener(req, timeout):
            self.assertEqual(req.full_url, "https://uploads.buffer.com/uploads")
            self.assertEqual(req.data, content)
            self.assertEqual(req.get_header("Upload-length"), str(len(content)))
            return Reply({"id": ASSET, "type":"video", "status":"ready"}, 201)
        self.assertEqual(upload_video("key", content, digest, opener=opener), ASSET)
        with self.assertRaises(ValueError):
            upload_video("key", content, "wrong", opener=lambda *a, **k:self.fail("network called"))

    def test_create_exact_slot_and_ai_disclosure(self):
        when = datetime(2027, 7, 1, 20, tzinfo=ZoneInfo("America/New_York"))
        now = datetime(2027, 7, 1, 12, tzinfo=timezone.utc)
        def opener(req, timeout):
            payload = json.loads(req.data)["variables"]["input"]
            self.assertEqual(payload["dueAt"], "2027-07-02T00:00:00Z")
            self.assertEqual(payload["channelId"], EXPECTED_CHANNEL_ID)
            self.assertEqual(payload["mode"], "customScheduled")
            self.assertTrue(payload["metadata"]["tiktok"]["isAiGenerated"])
            return Reply({"data":{"createPost":{"__typename":"PostActionSuccess",
                "post":{"id":POST,"channelId":EXPECTED_CHANNEL_ID,"dueAt":payload["dueAt"],
                        "status":"scheduled","assets":[{"id":ASSET}]}}}}, 200)
        self.assertEqual(create_scheduled_post("key", ASSET, CAPTION, when, now, opener=opener)["post_id"], POST)

    def test_uncertain_creation_has_no_automatic_retry_or_secret_leak(self):
        when = datetime(2027, 7, 1, 20, tzinfo=ZoneInfo("America/New_York"))
        now = datetime(2027, 7, 1, 12, tzinfo=timezone.utc)
        calls = []
        def opener(req, timeout):
            calls.append(1)
            return Reply({"errors":[{"message":"private-key"}]}, 200)
        with self.assertRaises(DeliveryUncertain) as caught:
            create_scheduled_post("key", ASSET, CAPTION, when, now, opener=opener)
        self.assertEqual(calls, [1])
        self.assertNotIn("private-key", str(caught.exception))

    def test_wrong_returned_channel_never_counts_as_scheduled(self):
        when = datetime(2027, 7, 1, 20, tzinfo=ZoneInfo("America/New_York"))
        now = datetime(2027, 7, 1, 12, tzinfo=timezone.utc)
        def opener(req, timeout):
            return Reply({"data":{"createPost":{"__typename":"PostActionSuccess",
                "post":{"id":POST,"channelId":"wrong","dueAt":"2027-07-02T00:00:00Z",
                        "status":"scheduled","assets":[{"id":ASSET}]}}}}, 200)
        with self.assertRaises(DeliveryUncertain):
            create_scheduled_post("key", ASSET, CAPTION, when, now, opener=opener)
