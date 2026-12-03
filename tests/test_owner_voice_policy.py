"""Generic voices must stop before networking, model loading or writing audio."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.owner_voice_policy import OwnerVoiceUnavailable
from src.voice import speak_nepali
from src.offline_voice import render_narration
from scripts.held_male_gita import main as held_main


class OwnerVoicePolicyTests(unittest.TestCase):
    def test_edge_stops_before_synthesis_and_output_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'new' / 'voice.mp3'
            with patch('src.voice.asyncio.run') as synth:
                with self.assertRaises(OwnerVoiceUnavailable):
                    speak_nepali('यसको अर्थ', output)
            synth.assert_not_called()
            self.assertFalse(output.parent.exists())

    def test_vits_stops_before_model_loading(self):
        with patch('src.offline_voice._load_voice') as load:
            with self.assertRaises(OwnerVoiceUnavailable):
                render_narration({}, Path('absent'), Path('absent'), Path('voice.wav'))
        load.assert_not_called()

    def test_retired_elevenlabs_script_cannot_call_provider(self):
        with patch('scripts.held_male_gita.get_json') as provider:
            with self.assertRaises(OwnerVoiceUnavailable):
                held_main()
        provider.assert_not_called()
