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
        tz = ZoneInfo("America/New_York")
        when = datetime(2027, 1, 1, 7, tzinfo=tz)
        now = datetime(2026, 12, 31, 0, tzinfo=timezone.utc)
        payload = scheduled_input(EXPECTED_CHANNEL_ID, "asset123", "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#गायत्रीमन्त्र #संस्कृत #NepaliBhakti", when, now)
        self.assertEqual(payload["dueAt"], "2027-01-01T12:00:00Z")
        self.assertEqual(payload["assets"], [{"video": {"id": "asset123"}}])
        self.assertEqual(payload["schedulingType"], "automatic")
        self.assertTrue(payload["aiAssisted"])
        for channel, time in (("fpl", when), (EXPECTED_CHANNEL_ID, when.replace(hour=6)),
                              (EXPECTED_CHANNEL_ID, now), (EXPECTED_CHANNEL_ID, when.replace(tzinfo=None))):
            with self.assertRaises(ValueError):
                scheduled_input(channel, "asset123", "caption", time, now)

    def test_eastern_slots_across_daylight_saving(self):
        caption = "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#गायत्रीमन्त्र #संस्कृत #NepaliBhakti"
        eastern = ZoneInfo("America/New_York")
        now = datetime(2026, 12, 31, tzinfo=timezone.utc)
        for month, expected_morning, expected_evening in ((1, "12:00:00", "01:00:00"), (7, "11:00:00", "00:00:00")):
            for hour, expected in ((7, expected_morning), (20, expected_evening)):
                local = datetime(2027, month, 2, hour, tzinfo=eastern)
                utc = local.astimezone(timezone.utc)
                self.assertEqual(utc.strftime("%H:%M:%S"), expected)
                self.assertEqual(utc.day, 2 if hour == 7 else 3)
                result = scheduled_input(EXPECTED_CHANNEL_ID, "asset123", caption, utc, now)
                self.assertEqual(result["dueAt"], utc.isoformat().replace("+00:00", "Z"))
                with self.assertRaises(ValueError):
                    scheduled_input(EXPECTED_CHANNEL_ID, "asset123", caption, local.replace(minute=15), now)
