"""The new series must never fall back to obsolete production paths."""
import ast
import json
import unittest
from pathlib import Path
from src.production_style import reject_legacy, RetiredProductionPath

ROOT = Path(__file__).resolve().parents[1]


class ProductionStyleTests(unittest.TestCase):
    def test_policy(self):
        p = json.loads((ROOT / "data/production_style_v2.json").read_text())
        self.assertEqual(p["first_post_number"], 1)
        self.assertFalse(p["release"]["enabled"])
        self.assertTrue(p["voice"]["owner_only"])
        self.assertIsNone(p["voice"]["nepali_fallback"])
        self.assertIsNone(p["voice"]["sanskrit_fallback"])
        self.assertFalse(p["voice"]["english"])
        self.assertIs(p["release"]["owner_authorized_auto_publish"], True)
        self.assertIn("Technical release held", p["release"]["reason"])
        self.assertEqual(p["first_post"]["selection"], "next_unused")
        self.assertEqual((p["video"]["width"], p["video"]["height"]), (2160, 3840))
        for key in ("subtitles", "footer", "narration_panels", "still_image_fallback"):
            self.assertIs(p["video"][key], False)
        self.assertEqual(p["schedule"]["timezone"], "America/New_York")
        self.assertEqual(p["schedule"]["morning"], "07:00")
        self.assertEqual(p["schedule"]["evening"], "20:00")
        self.assertEqual(p["schedule"]["prepare_morning"], "04:00")
        self.assertEqual(p["schedule"]["prepare_evening"], "17:00")
        self.assertEqual(p["schedule"]["production_lead_hours"], 3)
        self.assertEqual(p["schedule"]["reserve_slots"], 4)
        self.assertEqual(p["schedule"]["reserve"]["minimum_ready_before_first_release"], 4)
        self.assertTrue(p["schedule"]["reserve"]["keep_publishing_existing_approved_queue_when_below_target"])

    def test_legacy_rejects(self):
        with self.assertRaises(RetiredProductionPath):
            reject_legacy("old renderer")

    def test_entrypoints_have_gate_before_side_effects(self):
        for file, name in (("video_pipeline", "render"),
                           ("auto_renderer", "render_item"),
                           ("dual_poster", "execute_slot"),
                           ("maha_v4_video", "main"),
                           ("maha_original", "main")):
            tree = ast.parse((ROOT / "src" / (file + ".py")).read_text())
            fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
            body = fn.body
            if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                body = body[1:]
            self.assertIsInstance(body[0], ast.ImportFrom)
            self.assertEqual(body[0].module, "production_style")
            self.assertEqual(body[1].value.func.id, "reject_legacy")

    def test_retired_workflows_are_read_only(self):
        for file in ("cinematic-sample", "daily-mantras", "pilot-video",
                     "maha-mrityunjaya-sample", "maha-v4-review-preview"):
            s = (ROOT / ".github/workflows" / (file + ".yml")).read_text()
            self.assertIn("contents: read", s)
            for forbidden in ("git push", "gh release create", "  push:", "  schedule:", "python -m src."):
                self.assertNotIn(forbidden, s)
