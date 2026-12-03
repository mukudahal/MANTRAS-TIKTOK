import unittest
from src.automated_audio_qa import normalized, error_rate, classical_cues, narration_result
from src.chant_gate import ChantRejected


class AutomaticAudioTests(unittest.TestCase):
    def test_normalization_preserves_sounds(self):
        self.assertEqual(error_rate("कर्म । फल", "कर्मफल"), 0)
        self.assertGreater(error_rate("शान्ति", "सान्ति"), 0)
        self.assertGreater(error_rate("राम", "रम"), 0)

    def test_exact_untouched_recitation_only(self):
        cues = classical_cues(["राम", "कर्म"], [("राम", .1, .9), ("कर्म", 1, 2)], 2)
        self.assertEqual(cues[1]["start_seconds"], 1)
        for tokens in [[("रम", .1, .9), ("कर्म", 1, 2)],
                       [("रामकर्म", .1, 2)],
                       [("राम", .1, .9), ("कर्म", .5, 2)]]:
            with self.assertRaises(ChantRejected):
                classical_cues(["राम", "कर्म"], tokens, 2)

    def test_narration_confidence_and_text(self):
        self.assertTrue(narration_result("नमस्कार", "नमस्कार", [-.2], [.01])["screen_pass"])
        self.assertFalse(narration_result("नमस्कार", "नमस्कार", [-1], [.01])["screen_pass"])
        self.assertFalse(narration_result("नमस्कार", "", [], [])["screen_pass"])
        self.assertFalse(narration_result("नमस्कार", "नमस्कार", [-.2], [.01])["naturalness_certified"])
