"""Regression checks for the rejected historical Gayatri preview."""
import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GayatriRebuildTests(unittest.TestCase):
    def test_held_plan_keeps_canonical_text_and_no_subtitles(self):
        plan = json.loads((ROOT / "data/gayatri_rebuild_plan.json").read_text())
        catalog = json.loads((ROOT / "data/verified_mantras.json").read_text())
        verse = next(row for row in catalog if row["id"] == plan["id"])
        self.assertEqual(plan["sanskrit"], verse["sanskrit"])
        self.assertNotIn(plan["traditional_invocation"], plan["sanskrit"])
        self.assertFalse(plan["production_ready"])
        self.assertFalse(plan["voice"]["approved"])
        for key in ("subtitles", "burned_in_narration", "footer"):
            self.assertFalse(plan["visual"][key])
        self.assertEqual(plan["visual"]["format"], [2160, 3840, 30])

    def test_historical_entrypoint_fails_before_rendering(self):
        tree = ast.parse((ROOT / "src/cinematic_pilot.py").read_text())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                    and n.name == "main")
        self.assertIsInstance(main.body[0], ast.Raise)
        mod = ast.Module(body=[main], type_ignores=[])
        ns = {}
        exec(compile(mod, "<retired-pilot>", "exec"), ns)
        with self.assertRaisesRegex(RuntimeError, "Retired historical"):
            ns["main"]()

    def test_old_workflow_cannot_write_or_render(self):
        workflow = (ROOT / ".github/workflows/cinematic-sample.yml").read_text()
        self.assertIn("contents: read", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("python -m src.cinematic_pilot", workflow)
        self.assertNotIn("  push:", workflow)


if __name__ == "__main__":
    unittest.main()
