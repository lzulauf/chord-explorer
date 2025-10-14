"""
Core chord exploration logic separated from UI concerns.

This module contains the ChordExplorer class which handles:
- Chord construction from root notes, qualities, and extensions
- Playback management through the unified interface
- State management for current selections
- Musical logic for chord progression and theory
"""

from typing import Optional, Set, List, Dict, Callable, Any
from enum import Enum
import threading
import time

from chordelia.chords import Chord, ChordQuality, ChordExtension
from chordelia.notes import Note
from chord_explorer.playback_interface import ChordPlayer, AudioConfig, MIDIConfig
from chord_explorer.playback_adapters import AudioChordPlayer, MIDIChordPlayer


class PlaybackMode(Enum):
    """Playback mode options."""
    AUDIO = "audio"
    MIDI = "midi"


class ChordExplorer:
    """
    Core chord exploration engine that manages chord state and playback.
    
    This class handles all the musical logic for building chords from components
    and playing them back, without any UI dependencies.
    """
    
    def __init__(self):
        # Current chord state
        self.selected_root: Optional[str] = None
        self.selected_quality: Optional[str] = None  # 'dim', 'min', 'maj', 'sus'
        self.selected_extensions: Set[str] = set()  # {'11', 'm7', 'M7', '9'}
        self.high_octave_selected: bool = False
        
        # Playback state
        self.is_playing: bool = False
        self.playback_mode: PlaybackMode = PlaybackMode.MIDI
        self.current_player: Optional[ChordPlayer] = None
        self.current_chord: Optional[Chord] = None
        
        # Audio parameters
        self.waveform_name: str = "Sine"
        self.filter_cutoff: float = 0.8  # 0.1-1.0 range
        self.base_octave: int = 4
        self.strum_time: float = 0.0  # seconds
        
        # MIDI parameters  
        self.midi_port: Optional[str] = None
        self.midi_velocity: int = 64
        self.midi_channel: int = 0
        
        # Timers for strum effects
        self._strum_timers: List[threading.Timer] = []
        
        # Callbacks for UI updates
        self._chord_change_callbacks: List[Callable[[Optional[Chord]], None]] = []
        self._error_callbacks: List[Callable[[str], None]] = []
        
        # Keyboard mappings - consistent across CLI and GUI
        self.chord_type_keys = {
            'q': 'dim', 'w': 'min', 'e': 'maj', 'r': 'sus'
        }
        self.extension_keys = {
            'a': '11', 's': 'm7', 'd': 'M7', 'f': '9'
        }
        self.note_keys = {
            # Natural notes (white keys)
            'g': 'C', 'h': 'D', 'j': 'E', 'k': 'F', 
            'l': 'G', ';': 'A', "'": 'B', 'return': 'C8',
            # Sharp notes (black keys)  
            'y': 'C#', 'u': 'D#', 'o': 'F#', 'p': 'G#', '[': 'A#'
        }
        
        # Track pressed keys to prevent OS key repeat issues
        self.pressed_keys: Set[str] = set()
        
        # Track which keys are actively controlling the current state
        self.active_chord_type_key: Optional[str] = None
        self.active_extension_keys: Set[str] = set()
        self.active_root_key: Optional[str] = None
    
    def add_chord_change_callback(self, callback: Callable[[Optional[Chord]], None]) -> None:
        """Add a callback that gets called when the current chord changes."""
        self._chord_change_callbacks.append(callback)
    
    def add_error_callback(self, callback: Callable[[str], None]) -> None:
        """Add a callback that gets called when errors occur."""
        self._error_callbacks.append(callback)
    
    def _notify_chord_change(self) -> None:
        """Notify all callbacks about chord changes."""
        for callback in self._chord_change_callbacks:
            try:
                callback(self.current_chord)
            except Exception as e:
                print(f"Error in chord change callback: {e}")
    
    def _notify_error(self, message: str) -> None:
        """Notify all callbacks about errors."""
        for callback in self._error_callbacks:
            try:
                callback(message)
            except Exception as e:
                print(f"Error in error callback: {e}")
    
    # Root note selection
    def set_root_note(self, root: Optional[str]) -> None:
        """Set the root note for chord construction."""
        if root and root.endswith('8'):
            self.selected_root = root[:-1]  # Remove the '8'
            self.high_octave_selected = True
        else:
            self.selected_root = root
            self.high_octave_selected = False
        
        self._update_chord()
    
    def get_root_note(self) -> Optional[str]:
        """Get the current root note."""
        if self.selected_root and self.high_octave_selected:
            return self.selected_root + '8'
        return self.selected_root
    
    # Chord quality selection
    def set_chord_quality(self, quality: Optional[str]) -> None:
        """Set chord quality ('dim', 'min', 'maj', 'sus')."""
        self.selected_quality = quality
        self._update_chord()
    
    def get_chord_quality(self) -> Optional[str]:
        """Get the current chord quality."""
        return self.selected_quality
    
    # Extension management
    def toggle_extension(self, extension: str) -> None:
        """Toggle a chord extension ('11', 'm7', 'M7', '9')."""
        if extension in self.selected_extensions:
            self.selected_extensions.remove(extension)
        else:
            self.selected_extensions.add(extension)
        self._update_chord()
    
    def set_extensions(self, extensions: Set[str]) -> None:
        """Set all chord extensions at once."""
        self.selected_extensions = extensions.copy()
        self._update_chord()
    
    def get_extensions(self) -> Set[str]:
        """Get the current chord extensions."""
        return self.selected_extensions.copy()
    
    def clear_selection(self) -> None:
        """Clear all chord selections."""
        self.selected_root = None
        self.selected_quality = None
        self.selected_extensions.clear()
        self.high_octave_selected = False
        self._update_chord()
    
    # Audio parameters
    def set_waveform(self, waveform_name: str) -> None:
        """Set the waveform for audio playback."""
        self.waveform_name = waveform_name
        self._update_audio_params()
    
    def set_filter_cutoff(self, cutoff: float) -> None:
        """Set filter cutoff (0.1-1.0 range)."""
        self.filter_cutoff = cutoff
        self._update_audio_params()
    
    def set_base_octave(self, octave: int) -> None:
        """Set the base octave for chord playback."""
        self.base_octave = octave
        self._update_audio_params()
    
    def set_strum_time(self, strum_seconds: float) -> None:
        """Set strum time in seconds."""
        self.strum_time = strum_seconds
    
    # MIDI parameters
    def set_midi_port(self, port_name: Optional[str]) -> None:
        """Set MIDI output port."""
        self.midi_port = port_name
        if (self.is_playing and self.playback_mode == PlaybackMode.MIDI and 
            isinstance(self.current_player, MIDIChordPlayer)):
            self.current_player.set_output_port(port_name)
    
    def set_midi_velocity(self, velocity: int) -> None:
        """Set MIDI velocity (0-127)."""
        self.midi_velocity = velocity
        if (self.is_playing and self.playback_mode == PlaybackMode.MIDI and 
            isinstance(self.current_player, MIDIChordPlayer)):
            self.current_player.set_velocity(velocity)
    
    # Playback control
    def start_playback(self, mode: PlaybackMode = PlaybackMode.MIDI) -> bool:
        """Start chord playback in the specified mode."""
        if self.is_playing and self.playback_mode == mode:
            return True  # Already playing in this mode
        
        # Stop current playback if active
        self.stop_playback()
        
        self.playback_mode = mode
        
        try:
            if mode == PlaybackMode.MIDI:
                self._start_midi_playback()
            elif mode == PlaybackMode.AUDIO:
                self._start_audio_playback()
            
            self.is_playing = True
            self._play_current_chord()
            return True
            
        except Exception as e:
            self._notify_error(f"Failed to start {mode.value} playback: {e}")
            self.is_playing = False
            return False
    
    def stop_playback(self) -> None:
        """Stop chord playback."""
        if not self.is_playing:
            return
        
        self._cancel_strum_timers()
        
        if self.current_player:
            try:
                self.current_player.stop()
            except Exception as e:
                print(f"Error stopping playback: {e}")
            finally:
                self.current_player = None
        
        self.is_playing = False
    
    def switch_playback_mode(self, mode: PlaybackMode) -> bool:
        """Switch to a different playback mode."""
        if self.playback_mode == mode:
            return True
        
        was_playing = self.is_playing
        if was_playing:
            self.stop_playback()
        
        if was_playing:
            return self.start_playback(mode)
        else:
            self.playback_mode = mode
            return True
    
    # Core chord logic
    def _update_chord(self) -> None:
        """Update the current chord based on selections and trigger playback."""
        try:
            if not self.selected_root or not self.selected_quality:
                self.current_chord = None
                self._send_silence()
            else:
                self.current_chord = self._build_current_chord()
                self._play_current_chord()
                
        except Exception as e:
            self._notify_error(f"Error creating chord: {e}")
            self.current_chord = None
            self._send_silence()
        
        self._notify_chord_change()
    
    def _build_current_chord(self) -> Chord:
        """Build a Chord object from current selections."""
        if not self.selected_root:
            raise ValueError("No root note selected")
        
        # Map quality strings to ChordQuality enum
        quality_map = {
            'dim': ChordQuality.DIMINISHED,
            'min': ChordQuality.MINOR, 
            'maj': ChordQuality.MAJOR,
            'sus': ChordQuality.SUSPENDED_4
        }
        
        quality = quality_map[self.selected_quality]  # No default - should be guaranteed to exist
        
        # Map extension strings to ChordExtension enum
        extension_map = {
            '11': ChordExtension.ELEVENTH,
            'm7': ChordExtension.SEVENTH,  # Minor 7th maps to SEVENTH
            'M7': ChordExtension.MAJOR_SEVENTH,
            '9': ChordExtension.NINTH
        }
        
        extensions = [extension_map[ext] for ext in self.selected_extensions 
                     if ext in extension_map]
        
        # Create root note with octave information
        from chordelia.notes import Note
        octave = self.base_octave
        if self.high_octave_selected:
            octave += 1
        
        root_with_octave = Note(self.selected_root).with_octave(octave)
        
        # Create chord with root note that has octave information
        chord = Chord(root_with_octave, quality, extensions)
        return chord
    
    def _play_current_chord(self) -> None:
        """Play the current chord if playback is active."""
        if not self.is_playing or not self.current_player:
            return
        
        if not self.current_chord:
            self._send_silence()
            return
        
        # Use strum effect based on mode
        if self.strum_time > 0:
            self._start_strum_sequence(self.current_chord)
        else:
            self.current_player.play_chord(self.current_chord)
    
    def _send_silence(self) -> None:
        """Send silence to stop current chord."""
        self._cancel_strum_timers()
        if self.current_player and self.is_playing:
            self.current_player.play_chord(None)
    
    def _start_strum_sequence(self, chord: Chord) -> None:
        """Start a strum sequence for the given chord."""
        self._cancel_strum_timers()
        
        chord_notes = list(chord.notes)
        if not chord_notes:
            return
        
        # Start with just the root note
        from chordelia.chords import Chord as ChordClass
        root_chord = ChordClass.from_notes([chord_notes[0]], bass_note=chord.bass_note)
        self.current_player.play_chord(root_chord)
        
        # Schedule additional notes
        for i in range(1, len(chord_notes)):
            delay = self.strum_time * i
            notes_to_play = chord_notes[:i+1]
            partial_chord = ChordClass.from_notes(notes_to_play, bass_note=chord.bass_note)
            
            timer = threading.Timer(delay, lambda c=partial_chord: 
                                  self.current_player.play_chord(c) if self.current_player else None)
            timer.start()
            self._strum_timers.append(timer)
    
    def _cancel_strum_timers(self) -> None:
        """Cancel any ongoing strum timers."""
        for timer in self._strum_timers:
            timer.cancel()
        self._strum_timers.clear()
    
    def _start_midi_playback(self) -> None:
        """Initialize MIDI playback."""
        config = MIDIConfig(
            base_octave=self.base_octave,
            output_name=self.midi_port,
            channel=self.midi_channel,
            velocity=self.midi_velocity
        )
        self.current_player = MIDIChordPlayer(config)
        self.current_player.start()
    
    def _start_audio_playback(self) -> None:
        """Initialize audio playback."""
        from chordelia.audio_playback import Waveform
        
        # Map waveform names to enum values
        waveform_map = {
            "Sine": Waveform.SINE,
            "Square": Waveform.SQUARE,
            "Sawtooth": Waveform.SAWTOOTH,
            "Triangle": Waveform.TRIANGLE
        }
        
        waveform = waveform_map.get(self.waveform_name, Waveform.SINE)
        
        # Convert filter cutoff from 0.1-1.0 to Hz range
        filter_hz = 500 + (self.filter_cutoff * 19500)
        
        config = AudioConfig(
            base_octave=self.base_octave,
            waveform=waveform,
            filter_cutoff=filter_hz
        )
        
        self.current_player = AudioChordPlayer(config)
        self.current_player.start()
    
    def _update_audio_params(self) -> None:
        """Update audio parameters if currently playing audio."""
        if (self.is_playing and self.playback_mode == PlaybackMode.AUDIO and 
            isinstance(self.current_player, AudioChordPlayer)):
            
            octave = self.base_octave
            if self.high_octave_selected:
                octave += 1
            
            self.current_player.set_base_octave(octave)
            
            # Update waveform
            from chordelia.audio_playback import Waveform
            waveform_map = {
                "Sine": Waveform.SINE,
                "Square": Waveform.SQUARE,
                "Sawtooth": Waveform.SAWTOOTH,
                "Triangle": Waveform.TRIANGLE
            }
            if self.waveform_name in waveform_map:
                waveform = waveform_map[self.waveform_name]
                self.current_player.set_waveform(waveform)
            
            # Update filter
            filter_hz = 500 + (self.filter_cutoff * 19500)
            self.current_player.set_filter_cutoff(filter_hz)
    
    # Utility methods
    def get_current_chord(self) -> Optional[Chord]:
        """Get the currently constructed chord."""
        return self.current_chord
    
    def get_chord_name(self) -> str:
        """Get the name of the current chord."""
        if self.current_chord:
            return self.current_chord.name
        return "No chord selected"
    
    def get_chord_notes(self) -> List[str]:
        """Get the notes of the current chord (note names without octaves)."""
        if self.current_chord:
            return [str(note) for note in self.current_chord.notes]
        return []
    
    def get_playable_notes_with_octaves(self) -> List[str]:
        """Get the specific notes with octaves that will be played based on current settings."""
        if not self.current_chord:
            return []
        
        # Since the chord was constructed with a root note that has octave information,
        # all notes in the chord should already have appropriate octave information
        return [str(note) for note in self.current_chord.notes]
    
    def is_playback_active(self) -> bool:
        """Check if playback is currently active."""
        return self.is_playing
    
    def get_playback_mode(self) -> PlaybackMode:
        """Get the current playback mode."""
        return self.playback_mode
    
    # Keyboard event handling methods
    def handle_key_press(self, key: str) -> bool:
        """
        Handle a key press event. Returns True if the key was handled.
        
        Args:
            key: The key name (normalized to lowercase)
        """
        key = key.lower()
        
        # Prevent key repeat
        if key in self.pressed_keys:
            return True
        
        self.pressed_keys.add(key)
        
        # Handle chord type keys (toggle behavior)
        if key in self.chord_type_keys:
            chord_type = self.chord_type_keys[key]
            
            # Clear any active chord type first
            if self.active_chord_type_key:
                self.set_chord_quality(None)
                self.active_chord_type_key = None
            
            # Set new chord type
            self.set_chord_quality(chord_type)
            self.active_chord_type_key = key
            return True
        
        # Handle extension keys (press/hold behavior)
        if key in self.extension_keys:
            extension = self.extension_keys[key]
            
            # Ignore if already pressed (key repeat)
            if key in self.active_extension_keys:
                return True
            
            # Add this extension
            self.toggle_extension(extension)
            self.active_extension_keys.add(key)
            return True
        
        # Handle root note keys
        if key in self.note_keys:
            note = self.note_keys[key]
            
            # Clear any active root key first
            if self.active_root_key:
                self.active_root_key = None
            
            # Set new root note
            self.set_root_note(note)
            self.active_root_key = key
            return True
        
        # Handle parameter adjustment keys
        if key == 'z':  # Decrease octave
            self.set_base_octave(max(1, self.base_octave - 1))
            return True
        elif key == 'x':  # Increase octave  
            self.set_base_octave(min(8, self.base_octave + 1))
            return True
        elif key == 'c':  # Clear all selections
            self.clear_selection()
            return True
        elif key == 'space':  # Toggle playback mode
            new_mode = PlaybackMode.AUDIO if self.playback_mode == PlaybackMode.MIDI else PlaybackMode.MIDI
            self.switch_playback_mode(new_mode)
            return True
        
        return False
    
    def handle_key_release(self, key: str) -> bool:
        """
        Handle a key release event. Returns True if the key was handled.
        
        Args:
            key: The key name (normalized to lowercase)
        """
        key = key.lower()
        
        # Remove from pressed keys
        self.pressed_keys.discard(key)
        
        # Handle chord type key release (toggle off)
        if key in self.chord_type_keys and key == self.active_chord_type_key:
            self.set_chord_quality(None)
            self.active_chord_type_key = None
            return True
        
        # Handle extension key release
        if key in self.extension_keys and key in self.active_extension_keys:
            extension = self.extension_keys[key]
            self.toggle_extension(extension)  # Remove the extension
            self.active_extension_keys.remove(key)
            return True
        
        # Handle root note key release
        if key in self.note_keys and key == self.active_root_key:
            self.set_root_note(None)
            self.active_root_key = None
            return True
        
        return False
    
    def clear_keyboard_state(self) -> None:
        """Clear all keyboard state (useful when focus is lost)."""
        self.pressed_keys.clear()
        
        # Clear active selections
        if self.active_chord_type_key:
            self.set_chord_quality(None)
            self.active_chord_type_key = None
            
        if self.active_root_key:
            self.set_root_note(None)
            self.active_root_key = None
            
        # Note: Don't clear extension keys as they have persistent toggle behavior
    
    def get_keyboard_help(self) -> str:
        """Get a help string describing keyboard controls."""
        return """
Keyboard Controls:
  Chord Types (press and hold):
    Q = Diminished, W = Minor, E = Major, R = Sus4
  
  Extensions (toggle on/off):
    A = 11th, S = Minor 7th, D = Major 7th, F = 9th
  
  Root Notes (press and hold):
    Natural notes: G=C, H=D, J=E, K=F, L=G, ;=A, '=B
    Sharp notes:   Y=C#, U=D#, O=F#, P=G#, [=A#
    High C: Enter = C8 (one octave higher)
  
  Controls:
    Z/X = Decrease/Increase octave
    C = Clear all selections
    Space = Toggle MIDI/Audio mode
    ESC = Quit
        """
