import pytest
from chord_explorer.playback_adapters import AudioChordPlayer, MIDIChordPlayer
from chord_explorer.playback_interface import AudioConfig, MIDIConfig

def test_audio_chord_player_init():
    config = AudioConfig()
    player = AudioChordPlayer(config)
    assert player.config == config

def test_midi_chord_player_init():
    config = MIDIConfig()
    player = MIDIChordPlayer(config)
    assert player.config == config
