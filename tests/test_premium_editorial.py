import unittest
from src.premium_editorial import select

V = [{"key": "verse_a"}, {"key": "verse_b"}]
S = [{"key": "story_a_1"}, {"key": "story_a_2"}, {"key": "story_b_1"}]

def row(key, state):
    return {"editorial_key": key, "state": state}

class EditorialTests(unittest.TestCase):
    def test_morning_unique(self):
        self.assertEqual(select("morning", V, S, [row("verse_a", "sent")]), V[1])
    def test_morning_retry(self):
        self.assertEqual(select("morning", V, S, [row("verse_a", "failed")]), V[0])
    def test_evening_retry(self):
        self.assertEqual(select("evening", V, S, [row("story_a_1", "publish_failed")]), S[0])
    def test_unknown_blocks(self):
        self.assertIsNone(select("evening", V, S, [row("story_a_1", "unknown_delivery")]))
    def test_next_story(self):
        self.assertEqual(select("evening", V, S, [row(x["key"], "sent") for x in S[:2]]), S[2])
    def test_skip_rejected(self):
        with self.assertRaises(ValueError):
            select("evening", V, S, [row("story_a_2", "sent")])
    def test_independent(self):
        self.assertEqual(select("evening", V, S, [row("verse_a", "rendering")]), S[0])
    def test_exhaustion(self):
        self.assertIsNone(select("morning", V, S, [row(x["key"], "sent") for x in V]))
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            select("evening", V, S, [row("story_a_1", "sent")]*2)
