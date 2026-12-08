import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from src.buffer_direct_upload_plan import upload_headers, scheduled_input, EXPECTED_CHANNEL_ID, MAX_SINGLE_UPLOAD


class BufferDirectUploadPlanTests(unittest.TestCase):
    def test_upload_headers(self):
        h = upload_headers("org_123", 100)
        self.assertEqual(h["Upload-Length"], "100")
        self.assertEqual(h["Tus-Resumable"], "1.0.0")
        self.assertNotIn("Authorization", h)
        for bad in (0, True, MAX_SINGLE_UPLOAD + 1):
            with self.assertRaises(ValueError):
                upload_headers("org_123", bad)

    def test_exact_schedule_and_destination(self):
        tz = ZoneInfo("Asia/Kathmandu")
        when = datetime(2027, 1, 1, 6, tzinfo=tz)
        now = datetime(2026, 12, 31, 0, tzinfo=timezone.utc)
        payload = scheduled_input(EXPECTED_CHANNEL_ID, "asset123", "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#गायत्रीमन्त्र #संस्कृत #NepaliBhakti", when, now)
        self.assertEqual(payload["dueAt"], "2027-01-01T00:15:00Z")
        self.assertEqual(payload["assets"], [{"video": {"id": "asset123"}}])
        self.assertEqual(payload["schedulingType"], "automatic")
        self.assertTrue(payload["aiAssisted"])
        for channel, time in (("fpl", when), (EXPECTED_CHANNEL_ID, when.replace(hour=7)),
                              (EXPECTED_CHANNEL_ID, now), (EXPECTED_CHANNEL_ID, when.replace(tzinfo=None))):
            with self.assertRaises(ValueError):
                scheduled_input(channel, "asset123", "caption", time, now)
