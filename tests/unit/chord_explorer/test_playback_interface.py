import pytest
from chord_explorer.playback_interface import AudioConfig, MIDIConfig

def test_audio_config_init():
    config = AudioConfig()
    assert isinstance(config, AudioConfig)

def test_midi_config_init():
    config = MIDIConfig()
    assert isinstance(config, MIDIConfig)
