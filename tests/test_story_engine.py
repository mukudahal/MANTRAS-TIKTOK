import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from src.config import ROOT
from src.story_engine import compile_story, verify_narration


class StoryEngineTests(unittest.TestCase):
    def setUp(self):
        self.story, self.plan = [
            json.loads((ROOT / "data" / name / "nachiketa.json").read_text(encoding="utf-8"))
            for name in ("stories", "story_plans")
        ]

    def test_compiles_cited_episodes_with_new_opening_and_ending(self):
        result = compile_story(self.story, self.plan)
        first, second = result["episodes"]
        self.assertEqual(result["kind"], "original_retelling")
        self.assertEqual(first["total_parts"], 2)
        self.assertIn("२ भाग", first["intro_nepali"])
        self.assertIn("२ औँ भाग", second["intro_nepali"])
        self.assertIn("भोलि बेलुका सात बजे", first["outro_nepali"])
        self.assertIn("पूरा भयो", second["outro_nepali"])
        for episode in result["episodes"]:
            self.assertIsNone(episode["recap_scene"])
            self.assertLessEqual(episode["planned_seconds"], 300)
            shots = [episode["intro_scene"], *[shot for scene in episode["scenes"] for shot in scene["shots"]], episode["outro_scene"]]
            boundaries = [shot["start_seconds"] for shot in shots] + [episode["planned_seconds"]]
            self.assertEqual(boundaries, [0] + [shot["end_seconds"] for shot in shots])
            self.assertTrue(all(scene["citation"]["reference"] for scene in episode["scenes"]))

    def test_rejects_missing_repeated_and_reordered_beats(self):
        for new_id in (None, "invented", "first_two_boons", "question_at_the_rite"):
            with self.subTest(new_id=new_id):
                plan = copy.deepcopy(self.plan)
                plan["episodes"][0]["scenes"][1]["beat_id"] = new_id
                with self.assertRaisesRegex(ValueError, "source order"):
                    compile_story(self.story, plan)

    def test_cannot_add_narration_in_a_shot_plan(self):
        self.plan["episodes"][0]["scenes"][0]["narration"] = "नयाँ अप्रमाणित वाक्य।"
        with self.assertRaisesRegex(ValueError, "expected beat_id, shots"):
            compile_story(self.story, self.plan)

    def test_missing_citation_fails_closed(self):
        self.story["beats"][0]["source_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "missing cited source"):
            compile_story(self.story, self.plan)

    def test_300_seconds_allowed_but_301_rejected(self):
        shot = self.plan["episodes"][0]["scenes"][0]["shots"][0]
        initial = compile_story(self.story, self.plan)["episodes"][0]["planned_seconds"]
        shot["seconds"] += 300 - initial
        self.assertEqual(compile_story(self.story, self.plan)["episodes"][0]["planned_seconds"], 300)
        shot["seconds"] += 1
        with self.assertRaisesRegex(ValueError, "hard cap"):
            compile_story(self.story, self.plan)

    def test_rejects_short_episode_even_if_speech_fits(self):
        self.story["beats"] = self.story["beats"][:1]
        episode = self.plan["episodes"][0]
        episode["scenes"] = episode["scenes"][:1]
        self.story["beats"][0]["narration"] = "नचिकेताले प्रश्न गरे।"
        for shot in episode["scenes"][0]["shots"]:
            shot["seconds"] = 3
        self.plan["episodes"] = [episode]
        with self.assertRaisesRegex(ValueError, "at least 60"):
            compile_story(self.story, self.plan)

    def test_rejects_script_that_does_not_fit_scene(self):
        self.story["beats"][0]["narration"] *= 3
        with self.assertRaisesRegex(ValueError, "scene timing budget"):
            compile_story(self.story, self.plan)

    def test_measured_audio_hard_cap_and_episode_budget(self):
        with patch("src.story_engine.audio_duration", return_value=100.0):
            self.assertEqual(verify_narration(Path("audio.wav"), 100), 100)
        for limit, seconds in ((100, 100.01), (301, 300.01), (300, float("nan"))):
            with self.subTest(limit=limit, seconds=seconds):
                with patch("src.story_engine.audio_duration", return_value=seconds):
                    with self.assertRaisesRegex(ValueError, "episode budget"):
                        verify_narration(Path("audio.wav"), limit)
