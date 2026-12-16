import hashlib
from pathlib import Path
import tempfile
import unittest

from src.video_reserve import stage, plan, REVIEW_FIELDS


def voice_evidence(sha, slot):
    return {language: {"source": "owner_recording", "pronunciation_validated": True,
                       "naturalness_validated": True, "owner_identity_validated": True,
                       "usage_rights_validated": True, "output_sha256": sha,
                       "review_reference": "fixture only"}
            for language in (("sanskrit", "nepali") if slot == "morning" else ("nepali",))}


def media_probe(path):
    return {"streams": [
        {"codec_type":"video","codec_name":"h264","width":2160,"height":3840,"avg_frame_rate":"30/1","r_frame_rate":"30/1"},
        {"codec_type":"audio","codec_name":"aac"}],
        "format":{"duration":"60"}}


class ReserveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "private-reserve"
        self.source = Path(self.temp.name) / "input.mp4"

    def item(self, name, slot):
        self.source.write_bytes(name.encode())
        sha = hashlib.sha256(self.source.read_bytes()).hexdigest()
        return {"content_id": name, "slot": slot,
                "output_sha256": sha, "voice_review": voice_evidence(sha, slot),
                "native_4k_render_reviewed": True, "full_decode_passed": True,
                "editorial_key": ("verse_" if slot == "morning" else "story_") + name,
                "canonical_text": "उदाहरणका लागि मात्र परीक्षण " + name,
                "review_reference": "mock-test-evidence", **dict.fromkeys(REVIEW_FIELDS, True)}

    def test_four_distinct_items_balanced_then_replenish(self):
        for name, slot in (("a","morning"),("b","evening"),("c","morning"),("d","evening")):
            stage(self.root, self.source, self.item(name, slot), probe_media=media_probe)
        self.assertTrue(plan(self.root, probe_media=media_probe)["bootstrap_ready"])
        result = plan(self.root, consumed_ids=["a"], probe_media=media_probe)
        self.assertEqual(result["ready_total"], 3)
        self.assertEqual(result["replenish"], {"morning":1,"evening":0})
        self.assertTrue(result["existing_approved_publications_should_continue"])
        self.assertEqual((self.root/"a"/"video.mp4").read_bytes(), b"a")

    def test_reject_held_or_duplicate_and_tamper(self):
        receipt = self.item("a", "morning")
        receipt["release_approved"] = False
        with self.assertRaises(ValueError):
            stage(self.root, self.source, receipt, probe_media=media_probe)
        receipt["release_approved"] = True
        stage(self.root, self.source, receipt, probe_media=media_probe)
        with self.assertRaises(ValueError):
            stage(self.root, self.source, dict(receipt, content_id="b"), probe_media=media_probe)
        (self.root/"a"/"video.mp4").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            plan(self.root, probe_media=media_probe)

    def test_consumed_digest_excluded_even_without_id(self):
        receipt = self.item("a", "morning")
        stage(self.root, self.source, receipt, probe_media=media_probe)
        self.assertEqual(plan(self.root, consumed_hashes=[receipt["output_sha256"]],
                              probe_media=media_probe)["ready_total"], 0)


    def test_reencode_or_punctuation_cannot_reserve_same_content(self):
        original = self.item("first", "morning")
        stage(self.root, self.source, original, probe_media=media_probe)
        alias = self.item("alias", "morning")
        with self.assertRaisesRegex(ValueError, "already reserved"):
            stage(self.root, self.source, dict(alias, editorial_key=original["editorial_key"]), probe_media=media_probe)
        with self.assertRaisesRegex(ValueError, "already reserved"):
            stage(self.root, self.source, dict(alias, canonical_text="। " + original["canonical_text"] + " ॥"),
                  probe_media=media_probe)

    def test_missing_or_mismatched_editorial_identity_is_held(self):
        story = self.item("sample", "evening")
        for replacement in ({"editorial_key": "verse_gita_12_9"}, {"canonical_text": "English text only"}):
            with self.assertRaises(ValueError):
                stage(self.root, self.source, dict(story, **replacement), probe_media=media_probe)

    def test_reject_unqualified_narration_and_native_render(self):
        import copy
        valid = self.item("new", "morning")
        for source in ("espeak", "edge_tts", "generic_vits"):
            bad = copy.deepcopy(valid)
            bad["voice_review"]["sanskrit"]["source"] = source
            with self.assertRaisesRegex(ValueError, "fallback narration"):
                stage(self.root, self.source, bad, probe_media=media_probe)
        for field in ("pronunciation_validated", "owner_identity_validated", "usage_rights_validated"):
            bad = copy.deepcopy(valid)
            bad["voice_review"]["nepali"][field] = False
            with self.assertRaises(ValueError):
                stage(self.root, self.source, bad, probe_media=media_probe)
        with self.assertRaises(ValueError):
            stage(self.root, self.source, dict(valid, native_4k_render_reviewed=False), probe_media=media_probe)
        for width, fps, duration in ((1080, "30/1", "60"), (2160, "24/1", "60"), (2160, "30/1", "25")):
            def invalid_probe(path):
                data = media_probe(path)
                data["streams"][0].update(width=width, r_frame_rate=fps)
                data["format"]["duration"] = duration
                return data
            with self.assertRaisesRegex(ValueError, "locked production format"):
                stage(self.root, self.source, valid, probe_media=invalid_probe)
