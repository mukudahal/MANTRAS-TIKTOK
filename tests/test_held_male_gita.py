import json
import unittest
from pathlib import Path
from scripts.held_male_gita import compile_script, select_male_voice, verify_free_quota


class MaleNarrationTests(unittest.TestCase):
    def test_context_first(self):
        entry = json.loads(Path("data/gita_2_64_premium_narration.json").read_text())
        text = compile_script(entry)
        self.assertTrue(text.startswith(entry["context"]))
        self.assertIn("यसको अर्थ", text)
        with self.assertRaises(ValueError):
            compile_script({**entry, "voice_gender": "female"})
        with self.assertRaises(ValueError):
            compile_script({**entry, "context": ""})

    def test_male_only(self):
        male = {"voice_id": "abcdefghijklmnop1234", "category": "premade", "labels": {"gender": "male"}}
        female = {**male, "labels": {"gender": "female"}}
        self.assertEqual(select_male_voice([female, male]), male)
        with self.assertRaises(ValueError):
            select_male_voice([female])

    def test_no_paid_generation(self):
        q = {"tier": "free", "character_count": 10, "character_limit": 10000,
             "allowed_to_extend_character_limit": False, "can_use_usage_based_billing": False}
        self.assertEqual(verify_free_quota(q, "text")["remaining_characters"], 9990)
        for field, value in (("tier", "starter"), ("can_use_usage_based_billing", True),
                             ("allowed_to_extend_character_limit", None), ("character_limit", 10)):
            with self.assertRaises(ValueError):
                verify_free_quota({**q, field: value}, "text")
