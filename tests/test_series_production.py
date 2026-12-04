import unittest
from src.series_production import visual_handoff, next_episode

class SeriesProductionTests(unittest.TestCase):
    def scene(self, **changes):
        return dict(start_seconds=0, end_seconds=120, narration="कृष्णले अर्जुनलाई सम्झाए।",
                    language="ne-NP", source_reference="Bhagavad Gita 2.11",
                    setting="Kurukshetra battlefield chariot", characters=["Krishna", "Arjuna"],
                    action="Krishna addresses Arjuna", camera="two shot",
                    lighting="morning", motion="animated speaking and listening", **{}) | changes

    def test_both_slots_and_caps(self):
        self.assertFalse(visual_handoff("morning", [self.scene()])["release_ready"])
        self.assertEqual(visual_handoff("evening", [self.scene(end_seconds=300)])["duration_seconds"], 300)
        for slot, end in (("morning", 121), ("evening", 301)):
            with self.assertRaises(ValueError):
                visual_handoff(slot, [self.scene(end_seconds=end)])

    def test_rejects_reuse_gap_and_sanskrit_evening(self):
        old = visual_handoff("morning", [self.scene()])["scenes"]
        for seg, prior in ((self.scene(), old), (self.scene(start_seconds=1), []),
                           (self.scene(language="sa"), []), (self.scene(narration="Nepali"), [])):
            with self.assertRaises(ValueError):
                visual_handoff("evening", [seg], prior)

    def test_any_length_and_no_skipping(self):
        series = {"episodes": [{"id": str(i), "part": i} for i in range(1, 502)]}
        self.assertEqual(next_episode(series, ["1"])["part"], 2)
        self.assertIsNone(next_episode(series, [str(i) for i in range(1, 502)]))
        with self.assertRaises(ValueError):
            next_episode(series, ["2"])
