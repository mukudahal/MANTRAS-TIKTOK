import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.buffer_reserve_delivery import initialize, deliver, open_ledger
from src.buffer_preflight import EXPECTED_CHANNEL_ID
from src.buffer_queue_watchdog import iso
from src.video_reserve import stage, REVIEW_FIELDS
from test_video_reserve import voice_evidence

NOW = datetime(2035, 1, 1, 10, tzinfo=timezone.utc)
CAPTION = "गायत्री मन्त्रको सरल नेपाली अर्थ। ऋग्वेद ३.६२.१०\n#गायत्रीमन्त्र #संस्कृत #NepaliBhakti"
POLICY = {"release": {"enabled": True, "owner_authorized_auto_publish": True},
          "schedule": {"reserve": {"minimum_ready_before_first_release": 4}},
          "first_post": {"content_id": "rigveda_3_62_10"}}


def probe(path):
    return {"streams": [
        {"codec_type":"video","codec_name":"h264","width":2160,"height":3840,"avg_frame_rate":"30/1","r_frame_rate":"30/1"},
        {"codec_type":"audio","codec_name":"aac"}], "format":{"duration":"60"}}


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "reserve"
        self.video = Path(tmp.name) / "input.mp4"
        self.posts = []
        self.uploads = []
        self.creates = []
        self.addCleanup(patch.stopall)
        patch("src.buffer_reserve_delivery._historical_ids", return_value=(set(), set(), set())).start()

    def add(self, name, slot):
        self.video.write_bytes(name.encode())
        sha = hashlib.sha256(self.video.read_bytes()).hexdigest()
        stage(self.root, self.video, {"content_id":name, "slot":slot,
              "output_sha256":sha, "voice_review":voice_evidence(sha, slot),
              "native_4k_render_reviewed":True, "full_decode_passed":True,
              "editorial_key": ("verse_" if slot == "morning" else "story_") + name,
              "canonical_text": "उदाहरणका लागि मात्र परीक्षण " + name,
              "review_reference":"mock-reviewed", "caption":CAPTION,
              **dict.fromkeys(REVIEW_FIELDS, True)}, probe_media=probe)

    def fill(self):
        for name, slot in (("rigveda_3_62_10","morning"),("other","morning"),
                           ("story_a","evening"),("story_b","evening")):
            self.add(name, slot)

    def read(self, key, start, end):
        return [p for p in self.posts if iso(start) <= p["dueAt"] <= iso(end)]

    def upload(self, key, media, digest):
        self.uploads.append(media)
        return str(len(self.uploads)).zfill(24)

    def create(self, key, asset, caption, due, now):
        self.creates.append(caption)
        post_id = str(len(self.creates) + 100).zfill(24)
        self.posts.append({"id":post_id,"channelId":EXPECTED_CHANNEL_ID,
                           "dueAt":iso(due),"status":"scheduled","schedulingType":"automatic"})
        return {"post_id":post_id}

    def run_delivery(self, **kwargs):
        options = dict(now=NOW, policy=POLICY, probe_media=probe,
                       channel_reader=lambda *a: {"queue_paused":False},
                       posts_reader=self.read, uploader=self.upload, creator=self.create)
        options.update(kwargs)
        return deliver(self.root, "mock-key", EXPECTED_CHANNEL_ID, **options)

    def test_four_slots_and_restart_no_duplicate(self):
        self.fill()
        initialize(self.root)
        result = self.run_delivery()
        self.assertEqual(len(result), 4)
        self.assertEqual(result[0]["content_id"], "rigveda_3_62_10")
        self.assertEqual([r["number"] for r in result], [1,2,3,4])
        self.assertEqual(self.run_delivery(), [])
        self.assertEqual(len(self.uploads), 4)
        self.assertEqual(len(self.creates), 4)

    def test_release_hold_and_missing_ledger_and_bootstrap_shortfall(self):
        self.add("rigveda_3_62_10", "morning")
        with self.assertRaisesRegex(ValueError, "held"):
            self.run_delivery(policy={"release":{"enabled":False}})
        with self.assertRaisesRegex(ValueError, "ledger missing"):
            self.run_delivery()
        initialize(self.root)
        with self.assertRaisesRegex(ValueError, "four distinct"):
            self.run_delivery()
        self.assertEqual(self.uploads, [])

    def test_checked_in_policy_and_partial_authorization_block_all_io(self):
        def forbidden(*args, **kwargs):
            self.fail("Held policy must not touch Buffer or probe media")

        for policy in (None, {"release": {"enabled": True,
                                          "owner_authorized_auto_publish": False}},
                       {"release": {"enabled": False,
                                    "owner_authorized_auto_publish": True}}):
            with self.subTest(policy=policy):
                with self.assertRaisesRegex(ValueError, "held"):
                    self.run_delivery(policy=policy, channel_reader=forbidden,
                                      posts_reader=forbidden, uploader=forbidden,
                                      creator=forbidden, probe_media=forbidden)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.uploads, [])
        self.assertEqual(self.creates, [])

    def test_uncertain_create_is_not_retried_after_restart(self):
        self.fill()
        initialize(self.root)
        def uncertain(*args):
            raise TimeoutError("response lost")
        with self.assertRaises(TimeoutError):
            self.run_delivery(creator=uncertain)
        db = open_ledger(self.root)
        try:
            self.assertEqual(db.execute("SELECT state FROM delivery").fetchone()[0], "create_intent")
        finally:
            db.close()
        with self.assertRaisesRegex(ValueError, "Uncertain previous"):
            self.run_delivery()
        self.assertEqual(len(self.uploads), 1)
        self.assertEqual(self.creates, [])

    def test_created_post_readback_requires_exact_automatic_schedule(self):
        self.fill()
        initialize(self.root)
        def reminder(*args):
            receipt = self.create(*args)
            self.posts[-1]["schedulingType"] = "notification"
            return receipt
        with self.assertRaisesRegex(ValueError, "not independently confirmed"):
            self.run_delivery(creator=reminder)
        db = open_ledger(self.root)
        try:
            row = db.execute("SELECT state, post_id FROM delivery WHERE number=1").fetchone()
            self.assertEqual(row["state"], "create_intent")
            self.assertEqual(row["post_id"], self.posts[0]["id"])
        finally:
            db.close()
        with self.assertRaisesRegex(ValueError, "Uncertain previous"):
            self.run_delivery()
        self.assertEqual(len(self.uploads), 1)
        self.assertEqual(len(self.creates), 1)

    def test_created_post_missing_from_readback_never_retried(self):
        self.fill()
        initialize(self.root)
        with self.assertRaisesRegex(ValueError, "not independently confirmed"):
            self.run_delivery(posts_reader=lambda *args: [])
        with self.assertRaisesRegex(ValueError, "Uncertain previous"):
            self.run_delivery()
        self.assertEqual(len(self.creates), 1)
        self.assertEqual(len(self.uploads), 1)

    def test_untracked_slot_blocks_before_upload(self):
        self.fill()
        initialize(self.root)
        self.posts.append({"id":"manual","channelId":EXPECTED_CHANNEL_ID,
                           "dueAt":"2035-01-01T12:00:00Z","status":"scheduled"})
        with self.assertRaisesRegex(ValueError, "Untracked future"):
            self.run_delivery()
        self.assertEqual(self.uploads, [])

    def test_paused_queue_blocks(self):
        self.fill()
        initialize(self.root)
        with self.assertRaisesRegex(ValueError, "paused"):
            self.run_delivery(channel_reader=lambda *a: {"queue_paused":True})
        self.assertEqual(self.uploads, [])

    def test_sent_without_tiktok_receipt_is_never_confirmed_or_retried(self):
        self.fill()
        initialize(self.root)
        self.run_delivery()
        self.posts[0]["status"] = "sent"
        with self.assertRaisesRegex(ValueError, "without a verified TikTok receipt"):
            self.run_delivery()
        db = open_ledger(self.root)
        try:
            self.assertEqual(db.execute("SELECT state FROM delivery WHERE number=1").fetchone()[0], "scheduled")
        finally:
            db.close()
        self.assertEqual(len(self.uploads), 4)

    def test_historical_aliases_block_first_release(self):
        self.fill()
        initialize(self.root)
        with patch("src.buffer_reserve_delivery._historical_ids",
                   return_value=(set(), {"story_story_a"}, set())):
            with self.assertRaisesRegex(ValueError, "four distinct"):
                self.run_delivery()
        self.assertEqual(self.uploads, [])

    def test_editorial_rules_used_before_mock_buffer_upload(self):
        self.fill()
        initialize(self.root)
        folders = ("rigveda_3_62_10", "other", "story_a", "story_b")
        materials = []
        for name in folders:
            path = self.root / name / "review.json"
            receipt = json.loads(path.read_text())
            m = dict(slot=receipt["slot"], key=receipt["editorial_key"],
                     canonical_text=receipt["canonical_text"], script_sha256=name,
                     beats=[{"id":"a"}, {"id":"b"}])
            materials.append(m)
            receipt["daily_scene_review"] = {"reviewer":"fixture", "script_sha256":name,
                "scenes":[{"beat":b, "sha256":hashlib.sha256((name+b).encode()).hexdigest(),
                           "source_kind":"generated_motion", "matches_beat":True,
                           "style_continuity":True, "usage_rights":True} for b in ("a","b")]}
            path.write_text(json.dumps(receipt))
        target = self.root / "story_a" / "review.json"
        valid = target.read_text()
        broken = json.loads(valid)
        broken["daily_scene_review"]["scenes"][0]["matches_beat"] = False
        target.write_text(json.dumps(broken))
        policy = {**POLICY, "daily_editorial": {"version":"content-specific-v1"}}
        with patch("src.buffer_reserve_delivery.editorial_catalog",
                   return_value=(materials[:2], materials[2:])):
            with self.assertRaisesRegex(ValueError, "unrelated"):
                self.run_delivery(policy=policy)
            self.assertEqual(self.uploads, [])
            target.write_text(valid)
            # Reusing a scene across two otherwise approved pending videos must
            # fail before even Gayatri is uploaded, rather than mid-batch.
            other = self.root / "other" / "review.json"
            other_valid = other.read_text()
            reused = json.loads(other_valid)
            first_receipt = json.loads((self.root / "rigveda_3_62_10" / "review.json").read_text())
            reused["daily_scene_review"]["scenes"][0]["sha256"] = first_receipt["daily_scene_review"]["scenes"][0]["sha256"]
            other.write_text(json.dumps(reused))
            with self.assertRaisesRegex(ValueError, "reused"):
                self.run_delivery(policy=policy)
            self.assertEqual(self.uploads, [])
            self.assertEqual(self.creates, [])
            other.write_text(other_valid)
            result = self.run_delivery(policy=policy)
            self.assertEqual([x["content_id"] for x in result],
                             ["rigveda_3_62_10", "story_a", "other", "story_b"])
            self.assertIn(b"story_b", self.uploads)
            self.assertEqual(self.run_delivery(policy=policy), [])

    def test_default_policy_uses_real_editorial_catalog(self):
        initialize(self.root)
        with patch("src.buffer_reserve_delivery._read_policy", return_value=POLICY):
            with self.assertRaisesRegex(ValueError, "four distinct"):
                self.run_delivery(policy=None)
        self.assertEqual(self.uploads, [])

    def test_next_unused_first_post_excludes_historical_gayatri(self):
        self.fill()
        self.add("new_verse", "morning")
        initialize(self.root)
        policy = {**POLICY, "first_post": {"content_id": "rigveda_3_62_10", "selection": "next_unused"}}
        with patch("src.buffer_reserve_delivery._historical_ids",
                   return_value=({"rigveda_3_62_10"}, {"verse_rigveda_3_62_10"}, set())):
            result = self.run_delivery(policy=policy)
        self.assertEqual(len(result), 4)
        self.assertNotIn("rigveda_3_62_10", [item["content_id"] for item in result])

    def test_off_slot_active_post_blocks_before_upload(self):
        self.fill()
        initialize(self.root)
        self.posts.append({"id":"manual","channelId":EXPECTED_CHANNEL_ID,
                           "dueAt":"2035-01-01T12:30:00Z","status":"scheduled"})
        with self.assertRaisesRegex(ValueError, "outside canonical"):
            self.run_delivery()
        self.assertEqual(self.uploads, [])

    def test_gap_before_existing_reservation_never_silently_skipped(self):
        self.fill()
        initialize(self.root)
        self.run_delivery()
        first = self.posts.pop(0)
        db = open_ledger(self.root)
        try:
            db.execute("DELETE FROM delivery WHERE post_id=?", (first["id"],))
            db.commit()
        finally:
            db.close()
        with self.assertRaisesRegex(ValueError, "Gap before"):
            self.run_delivery()
        self.assertEqual(len(self.uploads), 4)

    def test_ledger_cannot_be_reinitialized(self):
        initialize(self.root)
        with self.assertRaises(FileExistsError):
            initialize(self.root)


if __name__ == "__main__":
    unittest.main()
