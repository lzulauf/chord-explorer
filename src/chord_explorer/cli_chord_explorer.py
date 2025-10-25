#!/usr/bin/env python3
"""
Interactive command-line chord explorer using real-time keyboard input.

This provides a headless interface for exploring chords with the same keyboard
controls as the GUI version, plus command line options for MIDI device selection.
"""

import sys
import argparse
import os
import threading
import time
from typing import Optional, Dict, Any, Set

# Cross-platform imports
try:
    from pynput import keyboard
    import colorama
    from colorama import Fore, Back, Style
    colorama.init()
    KEYBOARD_AVAILABLE = True
except ImportError:
    print("Required packages missing. Install with:")
    print("pip install pynput colorama")
    sys.exit(1)

from chord_explorer.chord_explorer import ChordExplorer, PlaybackMode, ArpMode

# Try to import MIDI support for device enumeration
try:
    from chordelia.midi_playback import get_midi_ports
    MIDI_AVAILABLE = True
except ImportError:
    MIDI_AVAILABLE = False


class ChordExplorerCLI:
    """Interactive keyboard-driven command-line interface for chord exploration."""
    
    def __init__(self, midi_device: Optional[str] = None, audio_mode: bool = False, 
                 debug: bool = False, interactive: bool = True):
        self.explorer = ChordExplorer()
        self.running = False
        self.show_help_overlay = False
        self.debug_mode = debug
        self.interactive_mode = interactive
        
        # Set up callbacks
        self.explorer.add_chord_change_callback(self._on_chord_change)
        self.explorer.add_error_callback(self._on_error)
        
        # No need for duplicate keyboard mappings - core explorer handles this
        
        # Parameter control keys
        self.waveforms = ["Sine", "Square", "Sawtooth", "Triangle"]
        self.current_waveform_index = 0
        
        # Initial setup
        self.initial_midi_device = midi_device
        self.prefer_audio = audio_mode
        
        # Display state
        self.last_status_lines = 0
        
        # Track last activity to detect stale keys
        self.last_key_activity = time.time()
        self.last_pressed_keys_state = set()
        
        # Track modifier keys for combinations
        self.ctrl_pressed = False
    
    def _on_chord_change(self, chord):
        """Handle chord changes - update display."""
        self._update_display()
    
    def _on_error(self, message: str):
        """Handle errors."""
        if self.debug_mode:
            print(f"{Fore.RED}DEBUG ERROR: {message}{Style.RESET_ALL}")
            import traceback
            traceback.print_exc()
        
        if self.interactive_mode:
            self._clear_display()
            print(f"{Fore.RED}⚠ Error: {message}{Style.RESET_ALL}")
            time.sleep(1)  # Brief pause to show error
            self._update_display()
        else:
            print(f"{Fore.RED}⚠ Error: {message}{Style.RESET_ALL}")
    
    def _clear_display(self):
        """Clear the terminal display."""
        if self.interactive_mode:
            os.system('cls' if os.name == 'nt' else 'clear')
    
    def _update_display(self):
        """Update the real-time status display."""
        self._clear_display()
        
        # Header
        print(f"{Fore.CYAN}🎵 Chordelia - Interactive Chord Explorer (CLI){Style.RESET_ALL}")
        print("=" * 60)
        
        # Current chord info
        current_chord = self.explorer.get_current_chord()
        if current_chord:
            chord_name = self.explorer.get_chord_name()
            chord_notes = self.explorer.get_chord_notes()
            notes_str = ", ".join(chord_notes)
        else:
            chord_name = ""
            notes_str = ""
            
        print(f"{Fore.GREEN}♪ Current Chord: {chord_name}{Style.RESET_ALL}")
        print(f"  Playing: {Fore.YELLOW}{notes_str}{Style.RESET_ALL}")
        print()
        
        # Current selections
        root = self.explorer.get_root_note()
        quality = self.explorer.get_chord_quality()
        additions = self.explorer.get_additions()
        if self.debug_mode:
            print(f"_update_display(additions={additions})")  # Debug line
        # Convert Interval objects to string labels for display
        addition_labels = [str(a) for a in additions]
        print(f"Root: {root or 'None' :<4}  |  Quality: {quality or 'None' :<4}  |  Additions: {', '.join(addition_labels) if addition_labels else 'None'}")
        # Playback status
        mode = self.explorer.get_playback_mode().value.upper()
        status = "ACTIVE" if self.explorer.is_playback_active() else "INACTIVE"
        color = Fore.GREEN if self.explorer.is_playback_active() else Fore.RED
        print(f"Playback: {color}{mode} ({status}){Style.RESET_ALL}")
        
        # Parameters
        print()
        print("Parameters:")
        print(f"  Waveform: {self.explorer.waveform_name}  |  Filter: {self.explorer.filter_cutoff:.1f}")
        print(f"  Octave: {self.explorer.base_octave}  |  Strum: {self.explorer.strum_time}s")
        # Arpeggiator status
        arp_status = 'ON' if getattr(self.explorer, 'arp_enabled', False) else 'OFF'
        arp_time = getattr(self.explorer, 'arp_time', 0.0)
        arp_mode = getattr(self.explorer, 'arp_mode', None)
        arp_octaves = getattr(self.explorer, 'arp_octaves', 1)
        arp_mode_name = arp_mode.name if arp_mode is not None else 'N/A'
        print(f"  Arpeggiator: {arp_status}  |  Time: {arp_time:.3f}s  |  Mode: {arp_mode_name}  |  Octaves: {arp_octaves}")
        if self.explorer.midi_port:
            print(f"  MIDI Port: {self.explorer.midi_port}")
        
        # Keyboard help
        print()
        if self.show_help_overlay:
            help_text = self.explorer.get_keyboard_help()
            print(f"{Fore.CYAN}{help_text}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}Additional CLI controls:")
            print(f"  F1 = Toggle help  |  M = Toggle MIDI/Audio mode")
            print(f"  1/2 = Change waveform  |  3/4 = Adjust filter  |  5/6 = Adjust octave")
            print(f"  7/8 = Adjust strum time  |  Space = Clear all")
            print(f"  V = Toggle arpeggiator  |  ,/. = Adjust arp time  |  N = Cycle arp mode")
            print(f"  B/T = Decrease/Increase arp octaves")
            print(f"  ESC = Quit{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}Press F1 again to hide help{Style.RESET_ALL}")
        else:
            print(f"{Fore.CYAN}Press F1 for keyboard shortcuts, ESC to quit{Style.RESET_ALL}")
        
        print()
    
    def run_interactive(self):
        """Run the real-time interactive keyboard interface."""
        self.running = True
        
        try:
            # Initialize display
            self._update_display()
            
            # Auto-start playback
            self._auto_start_playback()
            
            # Set up keyboard hooks
            self._setup_keyboard_hooks()
            
            # Main loop - just wait for keyboard events
            print(f"{Fore.GREEN}Ready! Use keyboard controls to explore chords...{Style.RESET_ALL}")
            
            while self.running:
                time.sleep(0.1)  # Small sleep to prevent busy waiting
                
        except KeyboardInterrupt:
            self.running = False
        finally:
            self._cleanup()
    
    def _auto_start_playback(self):
        """Auto-start playback based on preferences."""
        # Set initial MIDI port if specified
        if self.initial_midi_device:
            self.explorer.set_midi_port(self.initial_midi_device)
        
        # Choose mode
        if self.prefer_audio:
            mode = PlaybackMode.AUDIO
        else:
            mode = PlaybackMode.MIDI if MIDI_AVAILABLE else PlaybackMode.AUDIO
        
        success = self.explorer.start_playback(mode)
        if success:
            self._update_display()
        else:
            print(f"{Fore.RED}Failed to start {mode.value} playback{Style.RESET_ALL}")
    
    def _setup_keyboard_hooks(self):
        """Set up real-time keyboard event handling."""
        # Create keyboard listener with pynput
        self.keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )
        self.keyboard_listener.start()
    
    def _cleanup(self):
        """Clean up resources."""
        try:
            if hasattr(self, 'keyboard_listener'):
                self.keyboard_listener.stop()
        except Exception as e:
            pass  # Ignore cleanup errors
        try:
            self.explorer.stop_playback()
        except Exception as e:
            pass  # Ignore cleanup errors
        try:
            print(f"\n{Fore.CYAN}Goodbye! 🎵{Style.RESET_ALL}")
        except Exception as e:
            pass  # Ignore cleanup errors
    
    def _quit(self):
        """Quit the application."""
        self.running = False
    
    def _get_key_name(self, key):
        """Convert pynput key to normalized string name."""
        try:
            if hasattr(key, 'char') and key.char:
                return key.char.lower()
            else:
                # Handle special keys
                key_str = str(key).split('.')[-1].lower()
                # Map pynput special key names to our expected names
                key_mappings = {
                    'space': 'space',
                    'esc': 'esc', 
                    'f1': 'f1',
                    'ctrl_l': 'ctrl',
                    'ctrl_r': 'ctrl',
                }
                return key_mappings.get(key_str, key_str)
        except AttributeError:
            return str(key).split('.')[-1].lower()
    
    def _on_key_press(self, key):
        """Handle key press events using core explorer."""
        try:
            key_name = self._get_key_name(key)
            self.last_key_activity = time.time()
            if self.debug_mode:
                print(f"DEBUG: Key PRESS  '{key_name}', pressed_keys BEFORE: {self.explorer.pressed_keys}")
            if key_name == 'ctrl':
                self.ctrl_pressed = True
                return
            if key_name == 'esc':
                self.running = False
                return False
            elif key_name == 'f1':
                self._toggle_help()
                return
            elif key_name == 'space':
                self._clear_and_update()
                return
            elif key_name == 'm':
                self._toggle_playback_mode()
                return
            elif key_name == 'r' and self.ctrl_pressed:
                self._reset_stuck_keys()
                return
            elif key_name == '1':
                self._change_waveform(-1)
                return
            elif key_name == '2':
                self._change_waveform(1)
                return
            elif key_name == '3':
                self._adjust_filter(-0.1)
                return
            elif key_name == '4':
                self._adjust_filter(0.1)
                return
            elif key_name == '5':
                self._adjust_octave(-1)
                return
            elif key_name == '6':
                self._adjust_octave(1)
                return
            elif key_name == '7':
                self._adjust_strum(-0.025)
                return
            elif key_name == '8':
                self._adjust_strum(0.025)
                return
            elif key_name == 'v':
                # Toggle arpeggiator on/off
                if not self.explorer.arp_enabled:
                    if self.explorer.arp_time <= 0:
                        self.explorer.arp_time = 0.12
                    self.explorer.set_arpeggiator(True)
                else:
                    self.explorer.set_arpeggiator(False)
                self._update_display()
                return
            elif key_name == ',':
                # decrease arp time
                self.explorer.arp_time = max(0.01, round(self.explorer.arp_time - 0.02, 3))
                if self.explorer.arp_enabled:
                    self.explorer.set_arpeggiator(True, time=self.explorer.arp_time)
                self._update_display()
                return
            elif key_name == '.':
                # increase arp time
                self.explorer.arp_time = round(self.explorer.arp_time + 0.02, 3)
                if self.explorer.arp_enabled:
                    self.explorer.set_arpeggiator(True, time=self.explorer.arp_time)
                self._update_display()
                return
            elif key_name == 'b':
                # decrease arp octaves
                self.explorer.arp_octaves = max(1, int(self.explorer.arp_octaves) - 1)
                if self.explorer.arp_enabled:
                    self.explorer.set_arpeggiator(True, octaves=self.explorer.arp_octaves)
                self._update_display()
                return
            elif key_name == 't':
                # increase arp octaves
                self.explorer.arp_octaves = min(8, int(self.explorer.arp_octaves) + 1)
                if self.explorer.arp_enabled:
                    self.explorer.set_arpeggiator(True, octaves=self.explorer.arp_octaves)
                self._update_display()
                return
            elif key_name == 'n':
                # cycle arp mode
                modes = [ArpMode.UP, ArpMode.DOWN, ArpMode.UP_DOWN, ArpMode.RANDOM]
                idx = modes.index(self.explorer.arp_mode) if self.explorer.arp_mode in modes else 0
                self.explorer.arp_mode = modes[(idx + 1) % len(modes)]
                if self.explorer.arp_enabled:
                    self.explorer.set_arpeggiator(True, mode=self.explorer.arp_mode)
                self._update_display()
                return
            # Inversion controls: 9/0 to decrease/increase inversion
            elif key_name == '9':
                self._adjust_inversion(-1)
                return
            elif key_name == '0':
                self._adjust_inversion(1)
                return
            handled = self.explorer.handle_key_press(key_name)
            if handled:
                self._update_display()
        except Exception as e:
            print(f"Key press error: {e}")
            raise

    def _adjust_inversion(self, delta: int):
        """Adjust chord inversion (0=root, 1=1st, ...)."""
        # Assume self.explorer has inversion_index and set_inversion_index
        new_value = self.explorer.inversion_index + delta
        self.explorer.set_inversion_index(new_value)
        self._update_display()
    
    def _on_key_release(self, key):
        """Handle key release events using core explorer."""
        try:
            # Convert pynput key to string name
            key_name = self._get_key_name(key)
            
            # Update activity tracking
            self.last_key_activity = time.time()
            
            # Debug output if enabled
            if self.debug_mode:
                print(f"DEBUG: Key RELEASE '{key_name}', pressed_keys BEFORE: {self.explorer.pressed_keys}")
            
            # Track modifier key releases
            if key_name == 'ctrl':
                self.ctrl_pressed = False
                return
            
            # Delegate to core explorer
            handled = self.explorer.handle_key_release(key_name)
            
            if self.debug_mode:
                print(f"DEBUG: Key RELEASE '{key_name}', pressed_keys AFTER: {self.explorer.pressed_keys}, handled: {handled}")
            
            if handled:
                self._update_display()
                    
        except Exception as e:
            print(f"Key release error: {e}")
    
    def _toggle_help(self):
        """Toggle help overlay display."""
        self.show_help_overlay = not self.show_help_overlay
        self._update_display()
    
    def _quit(self):
        """Quit the application."""
        self.running = False
    
    def _clear_and_update(self):
        """Clear all selections and update display."""
        self.explorer.clear_selection()
        self._update_display()
    
    def _toggle_playback_mode(self):
        """Toggle between MIDI and audio playback."""
        current_mode = self.explorer.get_playback_mode()
        new_mode = PlaybackMode.AUDIO if current_mode == PlaybackMode.MIDI else PlaybackMode.MIDI
        
        if self.explorer.switch_playback_mode(new_mode):
            self._update_display()
    
    def _change_waveform(self, direction: int):
        """Change waveform (for audio mode)."""
        waveforms = ["Sine", "Square", "Sawtooth", "Triangle"]
        current = self.explorer.waveform_name
        try:
            current_index = waveforms.index(current)
            new_index = (current_index + direction) % len(waveforms)
            self.explorer.set_waveform(waveforms[new_index])
            self._update_display()
        except ValueError:
            pass  # Current waveform not in list
    
    def _adjust_filter(self, delta: float):
        """Adjust filter cutoff."""
        new_value = max(0.1, min(1.0, self.explorer.filter_cutoff + delta))
        self.explorer.set_filter_cutoff(new_value)
        self._update_display()
    
    def _adjust_octave(self, delta: int):
        """Adjust base octave."""
        new_value = max(1, min(8, self.explorer.base_octave + delta))
        self.explorer.set_base_octave(new_value)
        self._update_display()
    
    def _adjust_strum(self, delta: float):
        """Adjust strum time."""
        new_value = max(0.0, min(2.0, self.explorer.strum_time + delta))
        self.explorer.set_strum_time(new_value)
        self._update_display()
    
    def _reset_stuck_keys(self):
        """Reset stuck keys (workaround for keyboard library issues)."""
        print(f"{Fore.YELLOW}Resetting stuck keys: {self.explorer.pressed_keys}{Style.RESET_ALL}")
        self.explorer.clear_keyboard_state()
        self._update_display()
    
    def test_chord_creation(self):
        """Test chord creation with current settings and show detailed output."""
        print("Testing chord creation with current settings...")
        try:
            print(f"Root: {self.explorer.get_root_note()}")
            print(f"Quality: {self.explorer.get_chord_quality()}")
            print(f"Additions: {self.explorer.get_additions()}")
            print(f"Base Octave: {self.explorer.base_octave}")
            print(f"High Octave Selected: {self.explorer.high_octave_selected}")
            
            current_chord = self.explorer.get_current_chord()
            if current_chord:
                print(f"Chord Name: {self.explorer.get_chord_name()}")
                print(f"Note Names: {self.explorer.get_chord_notes()}")
            else:
                print("No chord created (no root note set)")
                
        except Exception as e:
            print(f"Error during chord testing: {e}")
            if self.debug_mode:
                import traceback
                traceback.print_exc()



def list_midi_devices():
    """List available MIDI devices."""
    if not MIDI_AVAILABLE:
        print("MIDI support not available. Install with: pip install chordelia[midi]")
        return
    
    try:
        ports = get_midi_ports()
        print("Available MIDI Output Ports:")
        if not ports:
            print("  No MIDI ports found")
        else:
            for i, port in enumerate(ports['output']):
                print(f"  {i}: {port}")
    except Exception as e:
        print(f"Error listing MIDI ports: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Interactive command-line chord explorer with real-time keyboard controls"
    )
    
    # Playback options
    parser.add_argument('--audio', action='store_true',
                       help='Use audio playback instead of MIDI (default: MIDI)')
    parser.add_argument('--midi-device', type=str,
                       help='MIDI device name to use (use --list-midi to see options)')
    parser.add_argument('--list-midi', action='store_true',
                       help='List available MIDI devices and exit')
    
    # Initial chord parameters
    parser.add_argument('--root', help='Initial root note (e.g., C, F#, C8)')
    parser.add_argument('--quality', choices=['dim', 'min', 'maj', 'sus'],
                       help='Initial chord quality')
    parser.add_argument('--additions', nargs='+', choices=['6', 'm7', 'M7', '9'],
                       help='Initial chord additions')
    
    # Audio parameters
    parser.add_argument('--waveform', choices=['Sine', 'Square', 'Sawtooth', 'Triangle'],
                       default='Sine', help='Initial waveform for audio mode')
    parser.add_argument('--octave', type=int, choices=range(1, 9), default=4,
                       help='Initial base octave (1-8)')
    
    # Debug and development options
    parser.add_argument('--debug', action='store_true',
                       help='Enable debug output (shows errors and detailed info)')
    parser.add_argument('--no-interactive', action='store_true',
                       help='Disable interactive screen clearing (useful for debugging)')
    parser.add_argument('--test-chord', action='store_true',
                       help='Test chord creation with current settings and exit')
    
    args = parser.parse_args()
    
    # Handle MIDI device listing
    if args.list_midi:
        list_midi_devices()
        return
    
    # Check if running with proper privileges (keyboard library may need admin on Windows)
    try:
        cli = ChordExplorerCLI(
            midi_device=args.midi_device,
            audio_mode=args.audio,
            debug=args.debug,
            interactive=not args.no_interactive
        )
    except Exception as e:
        print(f"Error initializing CLI: {e}")
        if "access" in str(e).lower() or "permission" in str(e).lower():
            print("\nNote: This program may need administrator/root privileges for keyboard access.")
            print("Try running as administrator (Windows) or with sudo (Linux/Mac).")
        return
    
    # Set initial parameters
    if args.root:
        cli.explorer.set_root_note(args.root)
    
    if args.quality:
        cli.explorer.set_chord_quality(args.quality)
    
    if args.additions:
        from chordelia.intervals import Interval
        valid_intervals = {'6': 'M6', 'm7': 'm7', 'M7': 'M7', '9': 'M9'}
        for add in args.additions:
            if add in valid_intervals:
                interval = Interval.from_string(valid_intervals[add])
                cli.explorer.add_addition(interval)
    
    if args.waveform:
        cli.explorer.set_waveform(args.waveform)
        # Update CLI's waveform index to match
        if args.waveform in cli.waveforms:
            cli.current_waveform_index = cli.waveforms.index(args.waveform)
    
    if args.octave:
        cli.explorer.set_base_octave(args.octave)
    
    # Handle test mode
    if args.test_chord:
        cli.test_chord_creation()
        return
    
    # Run interactive mode
    try:
        if cli.interactive_mode:
            print(f"{Fore.YELLOW}Starting interactive chord explorer...{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}Starting chord explorer in debug mode (no screen clearing)...{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Note: May require administrator privileges for keyboard access.{Style.RESET_ALL}")
        print()
        cli.run_interactive()
    except KeyboardInterrupt:
        pass  # Handled in cleanup
    except Exception as e:
        print(f"Error: {e}")
    finally:
        cli.explorer.stop_playback()


if __name__ == "__main__":
    main()
