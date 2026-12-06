"""Checkpoint 4 regression: complete source coverage and fail-closed waveform checks."""
import json
import unittest
from pathlib import Path

import numpy as np

from scripts.generate_held_owner_episode import episode_segments, checked_wave, RATE


class HeldOwnerEpisodeTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.story, self.plan = [
            json.loads((root / "data" / folder / "nachiketa.json").read_text(encoding="utf-8"))
            for folder in ("stories", "story_plans")
        ]

    def test_full_first_episode_not_excerpt(self):
        episode, segments = episode_segments(self.story, self.plan, 1)
        self.assertEqual(episode["planned_seconds"], 100)
        self.assertEqual([s["beat_id"] for s in segments],
                         [b["id"] for b in self.story["beats"][:3]])
        self.assertEqual([s["budget"] for s in segments], [36, 28, 36])
        self.assertEqual([s["text"] for s in segments],
                         [b["narration"] for b in self.story["beats"][:3]])
        self.assertEqual("\n\n".join(s["text"] for s in segments), episode["narration_nepali"])

    def test_second_episode_includes_recap_and_all_remaining_beats(self):
        episode, segments = episode_segments(self.story, self.plan, 2)
        self.assertEqual(episode["planned_seconds"], 102)
        self.assertEqual(segments[0]["text"], episode["recap_nepali"])
        self.assertEqual(segments[0]["budget"], 7)
        self.assertEqual([s["beat_id"] for s in segments[1:]],
                         [b["id"] for b in self.story["beats"][3:]])
        self.assertEqual(sum(s["budget"] for s in segments), 102)
        self.assertEqual(len({s["id"] for s in segments}), 4)

    def test_rejects_invalid_part_and_omitted_beat(self):
        for part in (0, 3, True):
            with self.subTest(part=part), self.assertRaises(ValueError):
                episode_segments(self.story, self.plan, part)
        self.plan["episodes"][1]["scenes"].pop()
        with self.assertRaises(ValueError):
            episode_segments(self.story, self.plan, 1)

    def test_wave_preserves_samples_and_rejects_over_budget(self):
        wave = 0.1 * np.sin(2 * np.pi * 180 * np.arange(RATE) / RATE)
        np.testing.assert_allclose(checked_wave(wave, RATE, 1), wave, atol=1e-8)
        with self.assertRaisesRegex(ValueError, "scene budget"):
            checked_wave(np.tile(wave, 2), RATE, 1)

    def test_wave_rejects_invalid_audio(self):
        for wave, rate in ((np.zeros(RATE), RATE), (np.full(RATE, np.nan), RATE),
                           (np.ones(RATE), RATE), (np.zeros((2, RATE)), RATE),
                           (np.array([]), RATE), (np.full(RATE, 0.1), 16000)):
            with self.subTest(rate=rate, shape=wave.shape), self.assertRaises(ValueError):
                checked_wave(wave, rate, 1)
