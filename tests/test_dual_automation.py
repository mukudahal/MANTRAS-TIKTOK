"""Fail-closed publication tests. No test sends posts to either platform."""
import tempfile
import unittest
from pathlib import Path

from src.dual_automation import (
    slot_name, select_unique_candidate, reserve_slot, update_platform,
    validate_assets, verify_release_settings, remember_remote_id, PublicationBlocked,
)


class DualPostingTests(unittest.TestCase):
    def item(self, ident="a", photos=None):
        return {
            "id": ident, "sanskrit": f"मन्त्रः {ident}",
            "verification_status": "verified",
            "scene_images": photos or ["red.png", "gold.png"],
        }

    def test_nepal_schedule_both_slots(self):
        self.assertEqual(slot_name("0 6 * * *"), "morning")
        self.assertEqual(slot_name("0 19 * * *"), "evening")
        with self.assertRaises(PublicationBlocked):
            slot_name("0 12 * * *")

    def test_retired_schedule_is_rejected(self):
        for cron in ("0 5 * * *", "0 18 * * *"):
            with self.assertRaises(PublicationBlocked):
                slot_name(cron)

    def test_same_mantra_never_reused_even_with_different_images(self):
        history = [{"slot_key": "2026-11-22:morning", "mantra_id": "a", "fingerprint": "unused",
                    "graphics_sha256": ["first", "second"]}]
        chosen = select_unique_candidate([self.item("a"), self.item("b")], history)
        self.assertEqual(chosen["id"], "b")

    def test_duplicate_graphics_blocked_across_posts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for n in ["red.png", "gold.png"]:
                (root/n).write_bytes(n.encode()*5000)
            approved = validate_assets(self.item("a"), root)
            history = [{"slot_key": "2026-11-22:morning", "mantra_id": "other",
                        "fingerprint": "something", "graphics_sha256": approved}]
            with self.assertRaises(PublicationBlocked):
                reserve_slot([], "2026-11-22:evening", self.item("a"), approved, history)

    def test_reject_same_graphic_twice_within_one_video(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"red.png").write_bytes(b"equal"*2048)
            (root/"gold.png").write_bytes(b"equal"*2048)
            with self.assertRaises(PublicationBlocked):
                validate_assets(self.item("a"), root)

    def test_ledger_reservation_blocks_two_slots_using_same_mantra(self):
        first = reserve_slot([], "2026-11-22:morning", self.item("a"),
                             ["f1", "f2"], [])
        with self.assertRaises(PublicationBlocked):
            reserve_slot(first, "2026-11-22:evening", self.item("a"), ["f3", "f4"], first)

    def test_platform_uncertain_upload_cannot_retry(self):
        ledger = reserve_slot([], "2026-11-22:morning", self.item("a"), ["f1", "f2"], [])
        update_platform(ledger, "2026-11-22:morning", "youtube", "in_flight")
        with self.assertRaises(PublicationBlocked):
            update_platform(ledger, "2026-11-22:morning", "youtube", "in_flight")
        update_platform(ledger, "2026-11-22:morning", "youtube", "complete", remote_id="abc")
        self.assertEqual(ledger[0]["platforms"]["youtube"]["remote_id"], "abc")

    def test_remember_tiktok_publish_id_once_before_upload(self):
        ledger = reserve_slot([], "2026-11-22:morning", self.item("a"), ["f1", "f2"], [])
        update_platform(ledger, "2026-11-22:morning", "tiktok", "in_flight")
        remember_remote_id(ledger, "2026-11-22:morning", "tiktok", "pub-123")
        self.assertEqual(ledger[0]["platforms"]["tiktok"]["remote_id"], "pub-123")
        with self.assertRaises(PublicationBlocked):
            remember_remote_id(ledger, "2026-11-22:morning", "tiktok", "new-id")

    def test_requires_explicit_publish_flags(self):
        with self.assertRaises(PublicationBlocked):
            verify_release_settings({"ENABLE_DUAL_PUBLICATION": "false"})
        with self.assertRaises(PublicationBlocked):
            verify_release_settings({"ENABLE_DUAL_PUBLICATION": "true",
                                     "YOUTUBE_CLIENT_ID": "a",
                                     "YOUTUBE_CLIENT_SECRET": "b",
                                     "YOUTUBE_REFRESH_TOKEN": "c",
                                     "TIKTOK_ACCESS_TOKEN": "d"})

if __name__ == "__main__":
    unittest.main()
