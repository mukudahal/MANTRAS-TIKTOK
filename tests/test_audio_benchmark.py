import unittest
from scripts.benchmark_audio import check_measurements


class AudioBenchmarkTests(unittest.TestCase):
    def test_expected_master(self):
        self.assertEqual(check_measurements(32.01, -14.2, -1.5, 32)["seconds"], 32.01)

    def test_reject_invalid_master(self):
        for vals in [(32, -20, -1.5, 32), (32, -14, -.1, 32),
                     (31, -14, -1.5, 32), (float("nan"), -14, -1.5, 32),
                     (0, -14, -1.5, 0)]:
            with self.subTest(vals=vals), self.assertRaises(ValueError):
                check_measurements(*vals)
