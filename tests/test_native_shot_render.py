import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.native_shot_render import settings, resume_native


class NativeShotTests(unittest.TestCase):
    def test_locked_settings_and_explicit_device(self):
        s = settings("OPTIX", 64, 1, 30)
        self.assertEqual((s["width"], s["height"], s["fps"]), (2160, 3840, 30))
        for args in (("auto", 64, 1, 30), ("CPU", 0, 1, 30), ("CPU", 64, 0, 30)):
            with self.assertRaises(ValueError):
                settings(*args)

    def test_resume_uses_native_dimensions_and_rejects_changed_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("src.native_shot_render.valid_frame", return_value=False) as check:
                data, missing = resume_native(root, "a", [1, 2])
                self.assertEqual(missing, [1, 2])
                self.assertEqual(check.call_args.args[-2:], (2160, 3840))
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                resume_native(root, "b", [1])
