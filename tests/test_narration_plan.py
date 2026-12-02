import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from src.narration_plan import plan_narration
from src.offline_voice import SYMBOLS, encode_phrase, render_narration

SSML = "{http://www.w3.org/2001/10/synthesis}"


class NarrationPlanTests(unittest.TestCase):
    def test_alias_break_and_rate_match_ssml_and_spoken_plan(self):
        plan = plan_narration("श्रीकृष्ण बोले। पशुपतिनाथ प्रसिद्ध छन्।", rate=92, pause_ms=425)
        root = ET.fromstring(plan["ssml"])
        self.assertEqual(root.attrib["{http://www.w3.org/XML/1998/namespace}lang"], "ne-NP")
        self.assertEqual(root.find(f"{SSML}prosody").get("rate"), "92%")
        self.assertEqual(root.find(f".//{SSML}break").get("time"), "425ms")
        self.assertEqual(root.find(f".//{SSML}sub").text, "श्रीकृष्ण")
        self.assertEqual(root.find(f".//{SSML}sub").get("alias"), "श्री कृष्ण")
        self.assertEqual(plan["phrases"][0], {
            "text": "श्रीकृष्ण बोले।", "spoken": "श्री कृष्ण बोले।", "pause_ms": 425,
        })
        self.assertEqual(plan["phrases"][1]["pause_ms"], 0)

    def test_alias_applies_to_a_complete_term_only(self):
        plan = plan_narration("श्रीकृष्णभक्तले श्रीकृष्ण सम्झे।")
        self.assertEqual(plan["phrases"][0]["spoken"], "श्रीकृष्णभक्तले श्री कृष्ण सम्झे।")

    def test_rejects_invalid_rate_pause_and_language(self):
        for kwargs in ({"rate": 121}, {"pause_ms": -10}, {"rate": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                plan_narration("नमस्कार।", **kwargs)
        with self.assertRaisesRegex(ValueError, "Nepali script"):
            plan_narration("Hello world")

    def test_nepali_tokens_match_the_model_and_do_not_drop_words(self):
        self.assertEqual(len(SYMBOLS), 71)
        tokens = encode_phrase("नेपाल।")
        self.assertEqual(tokens[::2], [0] * 6)
        self.assertEqual("".join(SYMBOLS[i] for i in tokens[1::2]), "नेपाल")
        self.assertEqual(encode_phrase("२"), encode_phrase("दुई"))
        for unsupported in ("१२", "Nepal", "2026"):
            with self.subTest(unsupported=unsupported), self.assertRaises(ValueError):
                encode_phrase(unsupported)

    def test_offline_renderer_rejects_mislabeled_container_before_loading_model(self):
        with self.assertRaisesRegex(ValueError, "must use a .wav path"):
            render_narration({}, Path("."), Path("."), Path("bad.mp3"))
