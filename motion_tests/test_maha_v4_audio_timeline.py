import unittest
from src.maha_v4_video import narration_timeline


class AudioDrivenTimelineTests(unittest.TestCase):
    def test_nepali_starts_after_unstretched_chant(self):
        chant_cues = [
            {"text": "line 1", "start_seconds": 0., "end_seconds": 3.0},
            {"text": "line 2", "start_seconds": 3., "end_seconds": 7.4},
        ]
        cues, duration = narration_timeline(chant_cues, 7.6, ["meaning 1", "meaning 2"],
                                            [4.2, 5.1], gap=.4)
        self.assertEqual(cues[0]["start_seconds"], 0.)
        self.assertEqual(cues[2]["start_seconds"], 7.6)
        self.assertAlmostEqual(cues[3]["start_seconds"], 12.2)
        self.assertAlmostEqual(duration, 17.7)
        self.assertEqual(cues[2]["kind"], "nepali")

    def test_fails_on_unrecorded_explanation(self):
        with self.assertRaises(ValueError):
            narration_timeline([{"start_seconds": 0}], 2, ["one"], [0])

if __name__ == "__main__":
    unittest.main()
