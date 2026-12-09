import io
import json
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from src.buffer_queue_watchdog import windows, reconcile, list_posts, EXPECTED_CHANNEL_ID, iso
from src.buffer_preflight import BufferPreflightError

ET = ZoneInfo("America/New_York")


class QueueWatchdogTests(unittest.TestCase):
    def test_four_future_slots_and_dst(self):
        now = datetime(2027, 3, 13, 4, tzinfo=ET)
        past, future = windows(now)
        self.assertEqual(len(future), 4)
        self.assertEqual([d.hour for d, _ in future], [7, 20, 7, 20])
        self.assertEqual([iso(d)[11:16] for d, _ in future], ["12:00", "01:00", "11:00", "00:00"])

    def test_missed_and_duplicate_slots_are_not_success(self):
        now = datetime(2026, 12, 9, 7, 21, tzinfo=ET)
        past, future = windows(now)
        due = future[0][0]
        p = {"id":"a", "status":"scheduled", "dueAt":iso(due)}
        result = reconcile(now, [p, dict(p, id="b")])
        self.assertEqual(next(x for x in result if x["due_utc"] == iso(due))["state"], "duplicate")
        self.assertEqual(next(x for x in result if x["slot"] == "2026-12-09:morning")["state"], "missing")

    def test_scheduled_past_deadline_is_not_sent(self):
        due = datetime(2026, 12, 9, 7, tzinfo=ET)
        post = {"id":"a", "status":"scheduled", "dueAt":iso(due)}
        now = due.replace(minute=25)
        item = next(x for x in reconcile(now, [post]) if x["slot"] == "2026-12-09:morning")
        self.assertEqual(item["state"], "not_delivered_scheduled")
        post["status"] = "sent"
        item = next(x for x in reconcile(now, [post]) if x["slot"] == "2026-12-09:morning")
        self.assertEqual(item["state"], "sent")

    def test_buffer_query_is_read_only_and_rejects_partial_results(self):
        now = datetime(2026, 12, 9, 7, tzinfo=ET)
        def opener(req, timeout):
            query = json.loads(req.data)["query"]
            self.assertTrue(query.startswith("query "))
            self.assertIn(EXPECTED_CHANNEL_ID, query)
            return io.BytesIO(json.dumps({"data":{"posts":{"pageInfo":{"hasNextPage":True},"edges":[]}}}).encode())
        with self.assertRaises(BufferPreflightError):
            list_posts("test", now, now, opener=opener)

    def test_buffer_query_accepts_empty_complete_results(self):
        now = datetime(2026, 12, 9, 7, tzinfo=ET)
        def opener(req, timeout):
            return io.BytesIO(json.dumps({"data":{"posts":{"pageInfo":{"hasNextPage":False},"edges":[]}}}).encode())
        self.assertEqual(list_posts("test", now, now, opener=opener), [])
