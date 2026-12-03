"""Generic voices must stop before networking, model loading or writing audio."""
import tempfile
import unittest
import hashlib
from pathlib import Path
from unittest.mock import patch

from src.owner_voice_policy import OwnerVoiceUnavailable, require_male_preview, MALE_PREVIEW_VOICE
from src.voice import speak_nepali
from src.offline_voice import render_narration
from scripts.held_male_gita import main as held_main
from src.config import Config
from scripts.generate_owner_voice_candidates import main as clone_main


class OwnerVoicePolicyTests(unittest.TestCase):
    def test_text_authorization_is_exact_and_still_male_preview_only(self):
        text = 'authorized test sentence'
        policy = {'sagar_preview_authorized_text_sha256': [hashlib.sha256(text.encode()).hexdigest()]}
        with patch('src.owner_voice_policy.json.loads', return_value=policy):
            require_male_preview(MALE_PREVIEW_VOICE, True, text)
            for voice, preview, script in [('ne-NP-HemkalaNeural', True, text),
                                           (MALE_PREVIEW_VOICE, False, text),
                                           (MALE_PREVIEW_VOICE, True, text + ' changed')]:
                with self.assertRaises(OwnerVoiceUnavailable):
                    require_male_preview(voice, preview, script)

    def test_unapproved_male_preview_text_stops_before_network(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'new' / 'voice.mp3'
            with patch('src.voice.asyncio.run') as synth:
                with self.assertRaisesRegex(OwnerVoiceUnavailable, 'text transfer'):
                    speak_nepali('unapproved script test', output, preview_only=True)
            synth.assert_not_called()
            self.assertFalse(output.parent.exists())

    def test_male_preview_is_explicit_and_female_is_rejected_before_network(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'voice.mp3'
            with patch('src.voice.asyncio.run') as synth:
                with self.assertRaises(OwnerVoiceUnavailable):
                    speak_nepali('यसको अर्थ', output,
                                 Config(voice='ne-NP-HemkalaNeural'), preview_only=True)
            synth.assert_not_called()
            self.assertFalse(output.exists())

    def test_clone_script_is_disabled_before_any_model_or_recording_access(self):
        with patch('scripts.generate_owner_voice_candidates.private_root') as root:
            with self.assertRaisesRegex(OwnerVoiceUnavailable, 'discontinued'):
                clone_main()
        root.assert_not_called()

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
