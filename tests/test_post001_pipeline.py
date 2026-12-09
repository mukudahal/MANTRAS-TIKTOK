"""Pure/mocked validation; no model loads, network, or publishing."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.generate_post001_audio import planned_text
from src.cinematic_assembly import validate_inputs

ROOT = Path(__file__).resolve().parents[1]


class Post001PipelineTests(unittest.TestCase):
    def test_exact_text_and_language_scope(self):
        plan = json.loads((ROOT / "data/gayatri_rebuild_plan.json").read_text())
        catalog = json.loads((ROOT / "data/verified_mantras.json").read_text())
        jobs = planned_text(plan, catalog)
        self.assertEqual([j[1] for j in jobs], ["sanskrit", "nepali", "nepali"])
        self.assertEqual(jobs[0][2], plan["sanskrit"])
        self.assertEqual(" ".join(j[2] for j in jobs[1:]), plan["nepali_narration"])
        plan["sanskrit"] += " wrong"
        with self.assertRaises(ValueError):
            planned_text(plan, catalog)

    def media(self, fps="30/1", duration="45"):
        return {"streams": [{"codec_type": "video", "width": 2160, "height": 3840,
                             "avg_frame_rate": fps, "r_frame_rate": fps}],
                "format": {"duration": duration}}

    def soundtrack(self, duration="45"):
        return {"streams": [{"codec_type": "audio"}], "format": {"duration": duration}}

    def test_matching_media(self):
        with patch("src.cinematic_assembly.probe", side_effect=[self.media(), self.soundtrack()]):
            self.assertEqual(validate_inputs("v", "a", "morning"), 45)

    def test_reject_wrong_fps(self):
        with patch("src.cinematic_assembly.probe", side_effect=[self.media("25/1"), self.soundtrack()]):
            with self.assertRaises(ValueError):
                validate_inputs("v", "a", "morning")

    def test_reject_cutoff(self):
        with patch("src.cinematic_assembly.probe", side_effect=[self.media(), self.soundtrack("46")]):
            with self.assertRaises(ValueError):
                validate_inputs("v", "a", "morning")

    def test_reject_subtitle_stream(self):
        m = self.media()
        m["streams"].append({"codec_type": "subtitle"})
        with patch("src.cinematic_assembly.probe", side_effect=[m, self.soundtrack()]):
            with self.assertRaises(ValueError):
                validate_inputs("v", "a", "morning")
