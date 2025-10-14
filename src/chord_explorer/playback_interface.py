"""
Common playback interface for unified chord playing.

This module defines a simple interface that both MIDI and audio players can implement,
eliminating the need for the interactive chord explorer to know about player differences.
"""

from abc import ABC, abstractmethod
from typing import Optional
from chordelia.chords import Chord


class ChordPlayer(ABC):
    """
    Abstract interface for chord playback engines.
    
    This interface provides the essential operations needed for interactive
    chord playing, abstracting away the differences between MIDI and audio.
    """
    
    @abstractmethod
    def play_chord(self, chord: Optional[Chord]) -> None:
        """
        Play a chord or stop playback.
        
        Args:
            chord: Chord to play, or None to stop/silence
        """
        pass
    
    @abstractmethod
    def start(self) -> None:
        """Initialize and start the playback engine."""
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """Stop playback and clean up resources."""
        pass
    
    @abstractmethod 
    def is_active(self) -> bool:
        """Check if the playback engine is currently active."""
        pass


class ChordPlayerConfig:
    """Configuration for chord players - simple data class."""
    
    def __init__(self, base_octave: int = 4):
        self.base_octave = base_octave


class AudioConfig(ChordPlayerConfig):
    """Audio-specific configuration."""
    
    def __init__(self, base_octave: int = 4, waveform=None, filter_cutoff: float = 8000.0):
        super().__init__(base_octave)
        self.waveform = waveform
        self.filter_cutoff = filter_cutoff


class MIDIConfig(ChordPlayerConfig):
    """MIDI-specific configuration."""
    
    def __init__(self, base_octave: int = 4, output_name: Optional[str] = None, 
                 channel: int = 0, velocity: int = 64):
        super().__init__(base_octave)
        self.output_name = output_name
        self.channel = channel  
        self.velocity = velocity
