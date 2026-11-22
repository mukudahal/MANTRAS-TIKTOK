"""Official TikTok media-transfer chunk invariants, without live API calls."""
import unittest
from src.tiktok_api import chunk_plan


class TikTokChunkRules(unittest.TestCase):
    def test_small_video_must_be_single_complete_chunk(self):
        self.assertEqual(chunk_plan(4 * 1024 * 1024), (4 * 1024 * 1024, 1))
    def test_medium_video_still_one_chunk(self):
        self.assertEqual(chunk_plan(17 * 1024 * 1024), (17 * 1024 * 1024, 1))
    def test_64mb_file_can_be_one_chunk(self):
        self.assertEqual(chunk_plan(64 * 1024 * 1024), (64 * 1024 * 1024, 1))
    def test_over_64mb_chunks_are_floor_not_ceil(self):
        size = 70 * 1024 * 1024 + 231
        chunk, count = chunk_plan(size)
        self.assertEqual(chunk, 10 * 1024 * 1024)
        self.assertEqual(count, size // chunk)
        last = size - (count - 1) * chunk
        self.assertTrue(chunk <= last <= 128 * 1024 * 1024)
    def test_zero_and_too_large_refused(self):
        for invalid in [0, -1, 5 * 1024 ** 3]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                chunk_plan(invalid)

if __name__ == "__main__":
    unittest.main()
