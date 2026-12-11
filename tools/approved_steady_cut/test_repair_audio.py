import unittest
import numpy as np
from repair_audio import fade, echo, cut_jump, verse, PINNED_VERSE


class AudioRepairTests(unittest.TestCase):
    def test_fades_preserve_length_and_interior(self):
        x=np.ones(4800)
        y=fade(x.copy())
        self.assertEqual(len(y),len(x))
        self.assertEqual(y[0],0)
        self.assertEqual(y[-1],0)
        self.assertEqual(y[2400],1)
    def test_echo_proxy_rejects_silence(self):
        with self.assertRaises(ValueError):
            echo(np.zeros(48000))
    def test_echo_proxy_detects_delayed_copy(self):
        rng=np.random.default_rng(42)
        x=rng.normal(0,.05,48000)
        y=x.copy()
        y[5760:]+=.7*x[:-5760]
        self.assertGreater(echo(y),echo(x))
    def test_cut_jump_detects_abrupt_edge(self):
        y=np.zeros((96000,2))
        y[48000:]=.3
        self.assertAlmostEqual(cut_jump(y,1),.3)
    def test_exact_verse_normalization(self):
        self.assertEqual(verse(PINNED_VERSE),"अथचित्तंसमाधातुंनशक्नोषिमयिस्थिरम्अभ्यासयोगेनततोमामिच्छाप्तुंधनञ्जय")
