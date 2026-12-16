import io
import json
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from src.buffer_queue_watchdog import (windows, reconcile, list_posts, EXPECTED_CHANNEL_ID, iso,
                                      assess, exit_status, tiktok_receipt)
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
        p = {"id":"a", "status":"scheduled", "dueAt":iso(due), "schedulingType":"automatic"}
        result = reconcile(now, [p, dict(p, id="b")])
        self.assertEqual(next(x for x in result if x["due_utc"] == iso(due))["state"], "duplicate")
        self.assertEqual(next(x for x in result if x["slot"] == "2026-12-09:morning")["state"], "missing")

    def test_scheduled_past_deadline_is_not_sent(self):
        due = datetime(2026, 12, 9, 7, tzinfo=ET)
        post = {"id":"a", "status":"scheduled", "dueAt":iso(due), "schedulingType":"automatic"}
        now = due.replace(minute=25)
        item = next(x for x in reconcile(now, [post]) if x["slot"] == "2026-12-09:morning")
        self.assertEqual(item["state"], "not_delivered_scheduled")
        post["status"] = "sent"
        item = next(x for x in reconcile(now, [post]) if x["slot"] == "2026-12-09:morning")
        self.assertEqual(item["state"], "sent_unverified")
        post.update(sentAt=iso(now), externalLink="https://www.tiktok.com/@mukundapdahal/video/1234567890123456789")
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


    def test_intentional_hold_is_not_delivery_or_watchdog_failure(self):
        now = datetime(2026, 12, 9, 7, 25, tzinfo=ET)
        policy = {"release": {"enabled": False, "reason": "Audio not reviewed"}}
        held = assess(now, [], {"queue_paused": False}, policy)
        self.assertEqual(held["release_state"], "held")
        self.assertTrue(held["watchdog_healthy"])
        self.assertFalse(held["release_slots_healthy"])
        self.assertEqual(held["reserve_shortfall"], 4)
        self.assertEqual(held["replenishment_required"], [])
        self.assertEqual(exit_status(held, "scheduled"), 0)
        _, future = windows(now)
        post = {"id": "unexpected", "dueAt": iso(future[0][0]), "status": "scheduled",
                "schedulingType": "automatic"}
        disputed = assess(now, [post], {"queue_paused": False}, policy)
        self.assertFalse(disputed["watchdog_healthy"])
        self.assertEqual(exit_status(disputed, "scheduled"), 1)
        self.assertEqual(exit_status(disputed, "preflight"), 1)
        self.assertTrue(disputed["manual_reconciliation_required"])

    def test_live_reserve_requires_automatic_dates_and_valid_delivery(self):
        now = datetime(2026, 12, 9, 7, 25, tzinfo=ET)
        policy = {"release": {"enabled": True}}
        past, future = windows(now)
        empty = assess(now, [], {"queue_paused": False}, policy)
        self.assertFalse(empty["release_slots_healthy"])
        self.assertEqual(exit_status(empty, "scheduled"), 1)
        posts = [{
            "id": str(i), "dueAt": iso(due), "schedulingType": "automatic",
            "status": "scheduled" if due > now else "sent",
            "sentAt": iso(due) if due <= now else None,
            "externalLink": f"https://www.tiktok.com/@mukundapdahal/video/12345678901234567{i}",
        } for i, (due, _) in enumerate(past + future)]
        good = assess(now, posts, {"queue_paused": False}, policy)
        self.assertTrue(good["release_slots_healthy"])
        self.assertEqual(exit_status(good, "scheduled"), 0)
        posts[-1]["schedulingType"] = "notification"
        bad = assess(now, posts, {"queue_paused": False}, policy)
        self.assertFalse(bad["release_slots_healthy"])
        self.assertEqual(bad["reserve_scheduled"], 3)

    def test_off_slot_active_post_is_reported_in_live_mode(self):
        now = datetime(2026, 12, 9, 7, 25, tzinfo=ET)
        post = {"id":"off-slot", "dueAt":iso(now.replace(hour=8)),
                "status":"scheduled", "schedulingType":"automatic"}
        report = assess(now, [post], {"queue_paused":False},
                        {"release":{"enabled":True}})
        self.assertIn("Active Buffer posts outside reserved slots", report["blockers"])

    def test_wrong_account_or_nonvideo_link_never_qualifies(self):
        now = datetime(2026, 12, 9, 7, 25, tzinfo=ET)
        post = {"dueAt": iso(now.replace(minute=0)), "sentAt": iso(now), "status": "sent"}
        for link in ("https://www.tiktok.com/@other/video/1234567890123456789",
                     "https://www.tiktok.com.example.com/@mukundapdahal/video/1234567890123456789",
                     "https://www.tiktok.com/@mukundapdahal"):
            self.assertIsNone(tiktok_receipt(dict(post, externalLink=link), now))

    def test_invalid_hold_policy_and_channel_pause(self):
        now = datetime(2026, 12, 9, 7, 25, tzinfo=ET)
        for release in ({"enabled": "false"}, {"enabled": False}):
            with self.assertRaises(ValueError):
                assess(now, [], {"queue_paused": False}, {"release": release})
        paused = assess(now, [], {"queue_paused": True},
                        {"release": {"enabled": False, "reason": "Media pending"}})
        self.assertFalse(paused["watchdog_healthy"])

    def test_partial_page_info_structure_fails_closed(self):
        now = datetime(2026, 12, 9, 7, tzinfo=ET)
        def opener(req, timeout):
            return io.BytesIO(json.dumps({"data":{"posts":{"pageInfo":None,"edges":[]}}}).encode())
        with self.assertRaises(BufferPreflightError):
            list_posts("test", now, now, opener=opener)
