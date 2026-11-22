import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from src.maha_v4_motion import (
    grapheme_typewriter, check_real_color_image,
    prepare_background, ken_burns, scene_at,
)

class MahaMotionTests(unittest.TestCase):
    def test_typewriter_does_not_split_vowel_sign(self):
        text = "त्र्यम्बकं यजामहे"
        visible = grapheme_typewriter(text, 2.5, 5)
        self.assertFalse(visible.endswith("\u094d"), "Must not end on a broken virama")

    def test_typewriter_finishes_before_line_ends(self):
        text = "सुगन्धिं पुष्टिवर्धनम् ।"
        self.assertEqual(grapheme_typewriter(text, 3.6, 3.5), text)

    def test_cue_scene_changes_follow_audio(self):
        cues = [
            {"start_seconds": 0., "end_seconds": 2.5},
            {"start_seconds": 2.5, "end_seconds": 5.0},
        ]
        self.assertEqual(scene_at(2.49, cues), 0)
        self.assertEqual(scene_at(2.5, cues), 1)

    def test_float_camera_motion_changes_scene(self):
        img = np.zeros((450, 280, 3), np.uint8)
        img[:, :140] = (180, 80, 25)
        img[:, 140:] = (30, 130, 230)
        bg = prepare_background(img, 180, 320)
        start = ken_burns(bg, 0, 5, 180, 320)
        end = ken_burns(bg, 5, 5, 180, 320)
        self.assertGreater(np.mean(np.abs(start.astype(float) - end.astype(float))), 1.)

    def test_reject_grayscale_scenes(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "bw.png"
            cv2.imwrite(str(file), np.full((460, 280, 3), 125, dtype=np.uint8))
            with self.assertRaisesRegex(ValueError, "grayscale"):
                check_real_color_image(file, 200, 300)

    def test_reject_insufficient_resolution(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "small.png"
            cv2.imwrite(str(file), np.full((150, 100, 3), (40, 130, 255), dtype=np.uint8))
            with self.assertRaisesRegex(ValueError, "1.3x"):
                check_real_color_image(file, 200, 300)

if __name__ == "__main__":
    unittest.main()
