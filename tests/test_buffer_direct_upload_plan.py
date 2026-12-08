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
        payload = scheduled_input(EXPECTED_CHANNEL_ID, "asset123", "नेपाली अर्थ", when, now)
        self.assertEqual(payload["dueAt"], "2027-01-01T00:15:00Z")
        self.assertEqual(payload["assets"], [{"video": {"id": "asset123"}}])
        self.assertEqual(payload["schedulingType"], "automatic")
        self.assertTrue(payload["aiAssisted"])
        for channel, time in (("fpl", when), (EXPECTED_CHANNEL_ID, when.replace(hour=7)),
                              (EXPECTED_CHANNEL_ID, now), (EXPECTED_CHANNEL_ID, when.replace(tzinfo=None))):
            with self.assertRaises(ValueError):
                scheduled_input(channel, "asset123", "caption", time, now)


class BufferQueuePlanningTests(unittest.TestCase):
    def test_respects_capacity_inventory_and_occupied_slot(self):
        from src.buffer_direct_upload_plan import available_slots
        zone = ZoneInfo("Asia/Kathmandu")
        now = datetime(2027, 1, 1, 6, tzinfo=zone)
        occupied = [datetime(2027, 1, 1, 19, tzinfo=zone)]
        slots = available_slots(now, occupied, queue_limit=10, queue_used=8, approved_count=14)
        self.assertEqual([s.isoformat() for s in slots],
                         ["2027-01-02T00:15:00+00:00", "2027-01-02T13:15:00+00:00"])
        self.assertEqual(len(available_slots(now, occupied, queue_limit=10,
                                           queue_used=8, approved_count=1)), 1)

    def test_respects_seven_local_days_and_no_past_slots(self):
        from src.buffer_direct_upload_plan import available_slots
        now = datetime(2027, 1, 1, 0, tzinfo=ZoneInfo("Asia/Kathmandu"))
        slots = available_slots(now, [], queue_limit=100, queue_used=0, approved_count=100)
        self.assertEqual(len(slots), 14)
        self.assertEqual(slots[0].isoformat(), "2027-01-01T00:15:00+00:00")
        self.assertEqual(slots[-1].isoformat(), "2027-01-07T13:15:00+00:00")

    def test_invalid_counts_and_unreconciled_slots_fail_closed(self):
        from src.buffer_direct_upload_plan import available_slots
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        for limit, used, approved in ((10, 11, 4), (10, 0, -1), (True, 0, 1), (10, 1.5, 1)):
            with self.subTest(limit=limit, used=used, approved=approved), self.assertRaises(ValueError):
                available_slots(now, [], queue_limit=limit, queue_used=used, approved_count=approved)
        with self.assertRaises(ValueError):
            available_slots(now, [now.replace(hour=1)], queue_limit=10, queue_used=0, approved_count=1)
        with self.assertRaises(ValueError):
            available_slots(now.replace(tzinfo=None), [], queue_limit=10, queue_used=0, approved_count=1)

    def test_full_queue_or_empty_inventory_returns_no_slots(self):
        from src.buffer_direct_upload_plan import available_slots
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(available_slots(now, [], queue_limit=10, queue_used=10, approved_count=14), ())
        self.assertEqual(available_slots(now, [], queue_limit=10, queue_used=0, approved_count=0), ())
