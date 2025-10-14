"""
Wrapper classes that adapt existing players to the common ChordPlayer interface.

These adapters allow the interactive chord explorer to use a unified interface
while preserving access to player-specific features when needed.
"""

from typing import Optional
from chord_explorer.playback_interface import ChordPlayer, AudioConfig, MIDIConfig
from chordelia.chords import Chord


class AudioChordPlayer(ChordPlayer):
    """Adapter for ContinuousChordPlayer that implements ChordPlayer interface."""
    
    def __init__(self, config: AudioConfig):
        self.config = config
        self._player = None
        self._is_started = False
    
    def play_chord(self, chord: Optional[Chord]) -> None:
        """Play a chord or send silence."""
        if self._player and self._is_started:
            self._player.update_chord(chord)
    
    def start(self) -> None:
        """Start the audio player."""
        if self._is_started:
            return
            
        try:
            from chordelia.audio_playback import ContinuousChordPlayer, AUDIO_AVAILABLE
            if not AUDIO_AVAILABLE:
                raise ImportError("Audio dependencies not available")
                
            self._player = ContinuousChordPlayer(base_octave=self.config.base_octave)
            
            # Apply configuration
            if self.config.waveform is not None:
                self._player.set_waveform(self.config.waveform)
            self._player.set_filter_cutoff(self.config.filter_cutoff)
            
            self._player.start()
            self._is_started = True
            
        except Exception as e:
            self._is_started = False
            raise e
    
    def stop(self) -> None:
        """Stop the audio player."""
        if self._player and self._is_started:
            try:
                self._player.stop()
            finally:
                self._is_started = False
                self._player = None
    
    def is_active(self) -> bool:
        """Check if audio playback is active."""
        return self._is_started and self._player is not None
    
    # Audio-specific methods for direct configuration
    def set_waveform(self, waveform):
        """Update waveform configuration."""
        self.config.waveform = waveform
        if self._player and self._is_started:
            self._player.set_waveform(waveform)
    
    def set_filter_cutoff(self, cutoff: float):
        """Update filter cutoff configuration."""
        self.config.filter_cutoff = cutoff
        if self._player and self._is_started:
            self._player.set_filter_cutoff(cutoff)
    
    def set_base_octave(self, octave: int):
        """Update base octave configuration."""
        self.config.base_octave = octave
        if self._player and self._is_started:
            self._player.set_base_octave(octave)


class MIDIChordPlayer(ChordPlayer):
    """Adapter for MIDIChordPlayer that implements ChordPlayer interface."""
    
    def __init__(self, config: MIDIConfig):
        self.config = config
        self._player = None
        self._is_started = False
    
    def play_chord(self, chord: Optional[Chord]) -> None:
        """Play a chord or send note-off events."""
        if self._player and self._is_started:
            self._player.update_chord(chord)
    
    def start(self) -> None:
        """Start the MIDI player."""
        if self._is_started:
            return
            
        try:
            from chordelia.midi_playback import MIDIChordPlayer as OriginalMIDIPlayer, _MIDI_AVAILABLE
            if not _MIDI_AVAILABLE:
                raise ImportError("MIDI dependencies not available")
                
            self._player = OriginalMIDIPlayer(
                output_name=self.config.output_name,
                channel=self.config.channel,
                base_octave=self.config.base_octave,
                default_velocity=self.config.velocity
            )
            self._is_started = True
            
        except Exception as e:
            self._is_started = False
            raise e
    
    def stop(self) -> None:
        """Stop the MIDI player."""
        if self._player and self._is_started:
            try:
                self._player.stop()
            finally:
                self._is_started = False
                self._player = None
    
    def is_active(self) -> bool:
        """Check if MIDI playback is active."""
        return self._is_started and self._player is not None
    
    # MIDI-specific methods for direct configuration
    def set_output_port(self, output_name: Optional[str]):
        """Change MIDI output port (requires restart)."""
        was_active = self.is_active()
        if was_active:
            self.stop()
        self.config.output_name = output_name
        if was_active:
            self.start()
    
    def set_velocity(self, velocity: int):
        """Update MIDI velocity."""
        self.config.velocity = velocity
        if self._player and self._is_started:
            self._player.set_velocity(velocity)
    
    def set_channel(self, channel: int):
        """Update MIDI channel."""
        self.config.channel = channel
        if self._player and self._is_started:
            self._player.set_channel(channel)
    
    def set_base_octave(self, octave: int):
        """Update base octave."""
        self.config.base_octave = octave
        # MIDI player doesn't have set_base_octave method, would need restart
        # For now, just update config - restart required for this to take effect
