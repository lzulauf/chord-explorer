"""
Interactive Chord Explorer - A GUI application for exploring chords interactively.

This example demonstrates:
- Separation of core logic from UI using ChordExplorer class  
- Real-time audio and MIDI playback with unified interface
- Professional GUI with toolbar and comprehensive controls
- Integration of music theory concepts with user interface

Requirements:
- tkinter (included with Python)
- sounddevice and numpy (pip install chordelia[audio])
- python-rtmidi (pip install chordelia[midi])

Usage:
    python examples/interactive_chord_explorer.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import math
from typing import Optional, Dict, Any

try:
    from chord_explorer.chord_explorer import ChordExplorer, PlaybackMode
    from chordelia import Chord, ChordQuality, ChordExtension, Note, NoteName
    CORE_AVAILABLE = True
except ImportError as e:
    print(f"Core chord explorer not available: {e}")
    CORE_AVAILABLE = False

try:
    from chordelia.audio_playback import Waveform
    AUDIO_AVAILABLE = True
except ImportError as e:
    print(f"Audio playback not available: {e}")
    print("Install with: pip install chordelia[audio]")
    AUDIO_AVAILABLE = False

try:
    from chordelia.midi_playback import get_midi_ports
    MIDI_AVAILABLE = True
except ImportError as e:
    print(f"MIDI playback not available: {e}")
    print("Install with: pip install chordelia[midi]")
    MIDI_AVAILABLE = False

# Import unified playback interface
try:
    from chord_explorer.playback_adapters import AudioChordPlayer, MIDIChordPlayer
    from chord_explorer.playback_interface import AudioConfig, MIDIConfig
except ImportError as e:
    print(f"Playback adapters not available: {e}")
    # Fallback to direct imports if needed


class RotaryKnob(tk.Frame):
    """A rotary knob widget implemented using a scale and visual circle."""
    
    def __init__(self, parent, label: str, values: list, default_index: int = 0, 
                 callback=None, **kwargs):
        # Set dark theme background for the knob widget frame
        kwargs.setdefault('bg', '#3a3a3a')
        super().__init__(parent, **kwargs)
        
        self.label = label
        self.values = values
        self.callback = callback
        self.current_index = default_index
        
        # Create label with dark theme styling
        self.label_widget = tk.Label(
            self, text=label, 
            font=('Segoe UI', 9, 'bold'), 
            fg='#e0e0e0',  # Light text
            bg='#3a3a3a'  # Dark widget background
        )
        self.label_widget.pack(pady=(0, 8))
        
        # Create visual knob (canvas circle) with dark background
        self.canvas = tk.Canvas(
            self, width=80, height=80, 
            bg='#4a4a4a', highlightthickness=0,  # Darker canvas background
            relief='flat'
        )
        self.canvas.pack()
        
        # Mouse drag variables
        self.dragging = False
        self.last_mouse_y = 0
        self.drag_sensitivity = 2.0  # Pixels per step
        
        # Bind mouse events for drag functionality
        self.canvas.bind("<Button-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        
        # Create scale (slider) - dark theme styling
        self.scale = tk.Scale(
            self, 
            from_=0, 
            to=len(values)-1, 
            orient=tk.HORIZONTAL,
            command=self._on_scale_change,
            length=60,
            width=8,
            showvalue=0,  # Hide the numeric value
            relief='flat',
            bg='#3a3a3a',  # Dark widget background
            troughcolor='#555555',  # Dark trough
            activebackground='#00aaff',  # Blue accent
            highlightthickness=0
        )
        self.scale.set(default_index)
        self.scale.pack(pady=(3, 0))
        
        # Current value label with dark theme styling
        self.value_label = tk.Label(
            self, text=str(values[default_index]), 
            font=('Segoe UI', 8, 'normal'), 
            fg='#b0b0b0',  # Lighter gray for secondary text
            bg='#3a3a3a',  # Dark widget background
            wraplength=80
        )
        self.value_label.pack(pady=(5, 0))
        
        # Draw initial knob
        self._draw_knob()
        
    def _on_scale_change(self, value):
        """Handle scale changes."""
        self.current_index = int(value)
        self._draw_knob()
        self.value_label.config(text=str(self.values[self.current_index]))
        
        if self.callback:
            self.callback(self.values[self.current_index])
    
    def _on_mouse_down(self, event):
        """Handle mouse button press on canvas."""
        self.dragging = True
        self.last_mouse_y = event.y
        self.canvas.config(cursor="sb_v_double_arrow")  # Vertical resize cursor
    
    def _on_mouse_drag(self, event):
        """Handle mouse drag on canvas."""
        if not self.dragging:
            return
        
        # Calculate vertical movement (up = negative, down = positive)
        delta_y = event.y - self.last_mouse_y
        self.last_mouse_y = event.y
        
        # Convert mouse movement to knob steps
        # Moving up (negative delta_y) increases value, moving down decreases
        steps = -delta_y / self.drag_sensitivity
        
        # Update current index
        new_index = self.current_index + steps
        new_index = max(0, min(len(self.values) - 1, new_index))  # Clamp to valid range
        
        # Only update if index actually changed
        if int(new_index) != self.current_index:
            self.current_index = int(new_index)
            self.scale.set(self.current_index)  # Update scale to match
            self._draw_knob()
            self.value_label.config(text=str(self.values[self.current_index]))
            
            if self.callback:
                self.callback(self.values[self.current_index])
    
    def _on_mouse_up(self, event):
        """Handle mouse button release."""
        self.dragging = False
        self.canvas.config(cursor="")  # Reset cursor
    
    def _draw_knob(self):
        """Draw the modern visual knob indicator."""
        self.canvas.delete("all")
        
        center_x, center_y = 40, 40
        outer_radius = 28
        inner_radius = 22
        
        # Draw shadow (offset circle for depth)
        shadow_offset = 2
        self.canvas.create_oval(
            center_x - outer_radius + shadow_offset, 
            center_y - outer_radius + shadow_offset,
            center_x + outer_radius + shadow_offset, 
            center_y + outer_radius + shadow_offset,
            fill='#cccccc', outline='', width=0
        )
        
        # Draw outer rim with gradient effect (multiple circles) - darker rim
        rim_colors = ['#666666', '#777777', '#888888', '#999999']
        for i, color in enumerate(rim_colors):
            r = outer_radius - i
            self.canvas.create_oval(
                center_x - r, center_y - r,
                center_x + r, center_y + r,
                fill=color, outline='', width=0
            )
        
        # Draw main knob body with metallic gradient - lighter body
        knob_colors = ['#f0f0f0', '#e0e0e0', '#d0d0d0', '#c0c0c0']
        for i, color in enumerate(knob_colors):
            r = inner_radius - i * 2
            if r > 0:
                self.canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    fill=color, outline='', width=0
                )
        
        # Calculate indicator position
        progress = self.current_index / (len(self.values) - 1) if len(self.values) > 1 else 0
        knob_angle = -135 + (progress * 270)  # -135° to +135° range
        angle = knob_angle - 90  # Rotate coordinate system
        angle_rad = math.radians(angle)
        
        # Draw progress arc (halo ring)
        if progress > 0:
            # We want: start at -135° and fill clockwise to current position
            # Problem: tkinter positive extent goes counter-clockwise
            # Solution: use negative extent to go clockwise
            
            # Convert our -135° start angle to tkinter coordinates
            # Back to original conversion: add 90°
            start_angle_tk = (-135 + 360) % 360  # 315° in tkinter
            
            # To fill clockwise from -135°, we need negative extent
            # The amount to fill is progress * 270°, but negative for clockwise
            filled_extent = -(progress * 270)  # Negative for clockwise
            
            self.canvas.create_arc(
                center_x - outer_radius + 3, center_y - outer_radius + 3,
                center_x + outer_radius - 3, center_y + outer_radius - 3,
                start=start_angle_tk, extent=filled_extent,
                outline='#00aaff', width=3, style='arc'
            )
        
        # Draw indicator dot
        indicator_radius = inner_radius - 6
        dot_x = center_x + indicator_radius * math.cos(angle_rad)
        dot_y = center_y + indicator_radius * math.sin(angle_rad)
        dot_size = 3
        
        # Indicator dot with glow effect
        self.canvas.create_oval(
            dot_x - dot_size - 1, dot_y - dot_size - 1,
            dot_x + dot_size + 1, dot_y + dot_size + 1,
            fill='#66ccff', outline='', width=0
        )
        self.canvas.create_oval(
            dot_x - dot_size, dot_y - dot_size,
            dot_x + dot_size, dot_y + dot_size,
            fill='#00aaff', outline='#ffffff', width=1
        )
        
        # Draw center highlight
        self.canvas.create_oval(
            center_x - 3, center_y - 3,
            center_x + 3, center_y + 3,
            fill='#ffffff', outline='#cccccc', width=1
        )
    
    def get_value(self):
        """Get the current selected value."""
        return self.values[self.current_index]
    
    def set_value(self, value):
        """Set the knob to a specific value."""
        if value in self.values:
            index = self.values.index(value)
            self.scale.set(index)
            self._on_scale_change(str(index))


class ChordExtensionManager:
    """Manages combinations of chord extensions, additions, and omissions."""
    
    EXTENSION_COMBINATIONS = [
        {"name": "None", "extensions": [], "additions": [], "omissions": []},
        {"name": "7th", "extensions": [ChordExtension.SEVENTH], "additions": [], "omissions": []},
        {"name": "maj7", "extensions": [ChordExtension.MAJOR_SEVENTH], "additions": [], "omissions": []},
        {"name": "9th", "extensions": [ChordExtension.NINTH], "additions": [], "omissions": []},
        {"name": "maj9", "extensions": [ChordExtension.MAJOR_NINTH], "additions": [], "omissions": []},
        {"name": "11th", "extensions": [ChordExtension.ELEVENTH], "additions": [], "omissions": []},
        {"name": "13th", "extensions": [ChordExtension.THIRTEENTH], "additions": [], "omissions": []},
        {"name": "add9", "extensions": [], "additions": [9], "omissions": []},
        {"name": "add11", "extensions": [], "additions": [11], "omissions": []},
        {"name": "no3", "extensions": [], "additions": [], "omissions": [3]},
        {"name": "no5", "extensions": [], "additions": [], "omissions": [5]},
        {"name": "7sus4", "extensions": [ChordExtension.SEVENTH], "additions": [4], "omissions": [3]},
        {"name": "maj7#11", "extensions": [ChordExtension.MAJOR_SEVENTH], "additions": [11], "omissions": []},
    ]
    
    @classmethod
    def get_names(cls):
        """Get list of extension combination names."""
        return [combo["name"] for combo in cls.EXTENSION_COMBINATIONS]
    
    @classmethod
    def get_combination(cls, name: str) -> Dict[str, Any]:
        """Get extension combination by name."""
        for combo in cls.EXTENSION_COMBINATIONS:
            if combo["name"] == name:
                return combo
        return cls.EXTENSION_COMBINATIONS[0]  # Return "None" as default


class InteractiveChordExplorer:
    """Main application class for the Interactive Chord Explorer (UI Layer)."""
    
    def __init__(self):
        # Check if core explorer is available
        if not CORE_AVAILABLE:
            raise ImportError("Core ChordExplorer module is required")
        
        # Initialize the core chord exploration engine
        self.explorer = ChordExplorer()
        
        # Set up callbacks to handle chord changes from the core
        self.explorer.add_chord_change_callback(self._on_chord_change)
        self.explorer.add_error_callback(self._on_error)
        
        # Initialize Tkinter UI
        self.root = tk.Tk()
        self.root.title("Interactive Chord Explorer - Chordelia")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Dark theme colors
        self.bg_color = '#2d2d2d'  # Dark gray background
        self.widget_bg = '#3a3a3a'  # Slightly lighter for widgets
        self.text_color = '#e0e0e0'  # Light gray text
        self.accent_color = '#00aaff'  # Blue accent
        
        # Apply dark theme to root window
        self.root.configure(bg=self.bg_color)
        
        # UI state tracking
        self.chord_display_text = None
        
        # Chord parameters for UI display
        self.root_notes = [
            "C", "C#", "D", "D#", "E", "F", 
            "F#", "G", "G#", "A", "A#", "B"
        ]
        
        # Waveforms for audio synthesis UI
        self.waveforms = ["Sine", "Square", "Sawtooth", "Triangle"]
        
        # Initialize tkinter variables for knobs
        self.waveform_var = tk.StringVar(value="Sine")
        self.filter_cutoff_var = tk.DoubleVar(value=0.8)
        self.octave_var = tk.IntVar(value=4)
        self.strum_var = tk.DoubleVar(value=0.0)
        
        # Keyboard mappings
        self.chord_type_keys = {
            'q': 'dim', 'w': 'min', 'e': 'maj', 'r': 'sus'
        }
        self.extension_keys = {
            'a': '11', 's': 'm7', 'd': 'M7', 'f': '9'
        }
        self.note_keys = {
            # Natural notes (white keys)
            'g': 'C', 'h': 'D', 'j': 'E', 'k': 'F', 
            'l': 'G', 'semicolon': 'A', 'apostrophe': 'B', 'Return': 'C8',
            # Sharp notes (black keys)  
            'y': 'C#', 'u': 'D#', 'o': 'F#', 'p': 'G#', 'bracketleft': 'A#'
        }
        
        # Track pressed keys to prevent OS key repeat issues
        self.pressed_keys = set()
        
        # Track which keys are actively controlling the current state
        self.active_chord_type_key = None
        self.active_extension_keys = set()
        self.active_root_key = None
        
        self.setup_ui()
        self._setup_keyboard_bindings()
        self._update_chord_display()
        
        # Auto-start playback after UI is fully loaded
        self.root.after(500, self.auto_start_playback)
    
    def _on_chord_change(self, chord):
        """Callback when chord changes in the core explorer."""
        # Update the UI display
        self._update_chord_display()
    
    def _on_error(self, message: str):
        """Callback when errors occur in the core explorer."""
        messagebox.showerror("Chord Explorer Error", message)
        
    def setup_ui(self):
        """Set up the user interface."""
        # Main title
        title = tk.Label(self.root, text="Interactive Chord Explorer", 
                        font=('Arial', 16, 'bold'))
        title.pack(pady=10)
        
        # Create toolbar
        self._create_toolbar()
        
        # Create knobs row
        self._create_knobs_row()
        
        # Create bottom section with chord buttons and keyboard
        self._create_bottom_section()
        
    def _create_toolbar(self):
        """Create the top toolbar with playback controls."""
        toolbar = tk.Frame(self.root, bg='#2b2b2b', relief='ridge', bd=2)
        toolbar.pack(fill=tk.X, padx=5, pady=(0, 10))
        
        # Playback mode selection
        mode_frame = tk.Frame(toolbar, bg='#2b2b2b')
        mode_frame.pack(side=tk.LEFT, padx=10, pady=5)
        
        mode_label = tk.Label(mode_frame, text="Mode:", 
                             font=('Arial', 9, 'bold'),
                             bg='#2b2b2b', fg=self.text_color)
        mode_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.mode_var = tk.StringVar(value=self.explorer.get_playback_mode().value)
        
        # Audio mode radio button
        audio_state = tk.NORMAL if AUDIO_AVAILABLE else tk.DISABLED
        self.audio_radio = tk.Radiobutton(
            mode_frame, text="Audio", 
            variable=self.mode_var, value="audio",
            command=self._on_mode_change,
            font=('Arial', 8),
            bg='#2b2b2b', fg=self.text_color,
            selectcolor='#555555',
            activebackground='#2b2b2b',
            state=audio_state
        )
        self.audio_radio.pack(side=tk.LEFT, padx=(0, 10))
        
        # MIDI mode radio button
        midi_state = tk.NORMAL if MIDI_AVAILABLE else tk.DISABLED
        self.midi_radio = tk.Radiobutton(
            mode_frame, text="MIDI", 
            variable=self.mode_var, value="midi",
            command=self._on_mode_change,
            font=('Arial', 8),
            bg='#2b2b2b', fg=self.text_color,
            selectcolor='#555555',
            activebackground='#2b2b2b',
            state=midi_state
        )
        self.midi_radio.pack(side=tk.LEFT, padx=(0, 10))
        
        # MIDI port selection (only show when MIDI is available)
        if MIDI_AVAILABLE:
            midi_port_label = tk.Label(mode_frame, text="Port:", 
                                     font=('Arial', 9, 'bold'),
                                     bg='#2b2b2b', fg=self.text_color)
            midi_port_label.pack(side=tk.LEFT, padx=(10, 5))
            
            # Get available MIDI ports
            self.midi_ports = get_midi_ports()
            port_options = ["Default"] + self.midi_ports.get('output', [])
            
            self.midi_port_var = tk.StringVar(value="Default")
            self.midi_port_combo = ttk.Combobox(
                mode_frame, 
                textvariable=self.midi_port_var,
                values=port_options,
                state='readonly',
                width=20,
                font=('Arial', 8)
            )
            self.midi_port_combo.pack(side=tk.LEFT, padx=(0, 5))
            self.midi_port_combo.bind('<<ComboboxSelected>>', self._on_midi_port_change)
            
            # Refresh ports button
            refresh_button = tk.Button(
                mode_frame, text="🔄", 
                command=self._refresh_midi_ports,
                font=('Arial', 8),
                bg='#3a3a3a', fg=self.text_color,
                relief='flat', bd=1,
                width=3, height=1
            )
            refresh_button.pack(side=tk.LEFT, padx=(0, 10))
        
    def _create_knobs_row(self):
        """Create the row of knobs with chord info in center."""
        knobs_main_frame = tk.Frame(self.root, bg=self.bg_color)
        knobs_main_frame.pack(pady=15)
        
        # Left knobs frame
        left_knobs_frame = tk.Frame(knobs_main_frame, bg=self.bg_color)
        left_knobs_frame.pack(side=tk.LEFT, padx=20)
        
        # Waveform knob
        waveform_names = list(self.waveforms.keys())
        self.waveform_knob = RotaryKnob(
            left_knobs_frame, "Waveform", waveform_names,
            default_index=0, callback=self._on_audio_change
        )
        self.waveform_knob.grid(row=0, column=0, padx=10)
        
        # Filter knob
        filter_range = [f"{i/10.0:.1f}" for i in range(1, 11)]  # 0.1 to 1.0
        self.filter_knob = RotaryKnob(
            left_knobs_frame, "Filter Cutoff", filter_range,
            default_index=7, callback=self._on_audio_change  # Default to 0.8
        )
        self.filter_knob.grid(row=0, column=1, padx=10)
        
        # Center frame for chord info
        center_frame = tk.Frame(knobs_main_frame, bg=self.bg_color)
        center_frame.pack(side=tk.LEFT, padx=40)
        
        # Current chord display
        self.chord_label = tk.Label(
            center_frame, text="C Major",
            font=('Arial', 14, 'bold'),
            bg=self.bg_color, fg=self.text_color,
            width=20, height=2,
            anchor='center'
        )
        self.chord_label.pack(pady=5)
        
        # Notes display
        self.notes_label = tk.Label(
            center_frame, text="C - E - G",
            font=('Arial', 10),
            bg=self.bg_color, fg=self.text_color,
            width=20, height=1,
            anchor='center'
        )
        self.notes_label.pack()
        
        # Right knobs frame  
        right_knobs_frame = tk.Frame(knobs_main_frame, bg=self.bg_color)
        right_knobs_frame.pack(side=tk.LEFT, padx=20)
        
        # Octave knob
        octave_values = [str(i) for i in range(2, 8)]
        self.octave_knob = RotaryKnob(
            right_knobs_frame, "Octave", octave_values,
            default_index=2, callback=self._on_audio_change  # Default to octave 4
        )
        self.octave_knob.grid(row=0, column=0, padx=10)
        
        # Strum knob  
        strum_values = ["0.00s", "0.05s", "0.10s", "0.15s", "0.20s"]
        self.strum_knob = RotaryKnob(
            right_knobs_frame, "Strum", strum_values,
            default_index=0, callback=self._on_audio_change
        )
        self.strum_knob.grid(row=0, column=1, padx=10)
        
        # Inversion knob
        inversion_values = ["Root", "1st", "2nd", "3rd"]
        self.inversion_knob = RotaryKnob(
            right_knobs_frame, "Inversion", inversion_values,
            default_index=0, callback=self._on_chord_change
        )
        self.inversion_knob.grid(row=1, column=0, padx=10)
        
    def _create_bottom_section(self):
        """Create the bottom section with chord buttons and keyboard."""
        bottom_frame = tk.Frame(self.root, bg=self.bg_color)
        bottom_frame.pack(pady=20, fill=tk.BOTH, expand=True)
        
        # Left side - chord buttons
        self._create_chord_buttons(bottom_frame)
        
        # Right side - piano keyboard
        self._create_piano_keyboard(bottom_frame)
        
    def _create_chord_buttons(self, parent):
        """Create chord selection buttons frame."""
        # Create chord selection buttons frame
        chord_buttons_frame = tk.Frame(parent, bg=self.bg_color)
        chord_buttons_frame.pack(side=tk.LEFT, padx=20, fill=tk.Y)
        
        # Chord buttons title
        chord_title = tk.Label(chord_buttons_frame, text="Chord Quality", 
                              font=('Arial', 10, 'bold'),
                              bg=self.bg_color, fg=self.text_color)
        chord_title.grid(row=0, column=0, columnspan=4, pady=(0, 5))
        
        # Initialize chord selection state
        self.selected_quality = None  # None, 'dim', 'min', 'maj', 'sus'
        self.selected_extensions = set()  # Can contain '6', 'm7', 'M7', '9'
        
        # Create chord type buttons (top row)
        self.chord_type_buttons = {}
        chord_types = [('Dim', 'dim'), ('Min', 'min'), ('Maj', 'maj'), ('Sus', 'sus')]
        
        for i, (label, value) in enumerate(chord_types):
            btn = tk.Button(
                chord_buttons_frame, text=label,
                command=lambda v=value: self._on_chord_type_click(v),
                font=('Arial', 9, 'bold'),
                bg=self.widget_bg, fg=self.text_color,
                activebackground='#555555', activeforeground=self.text_color,
                relief='raised', bd=2,
                width=5, height=2
            )
            btn.grid(row=1, column=i, padx=2, pady=2)
            self.chord_type_buttons[value] = btn
        
        # Create extension buttons (bottom row)  
        self.extension_buttons = {}
        extensions = [('11', '11'), ('m7', 'm7'), ('M7', 'M7'), ('9', '9')]
        
        for i, (label, value) in enumerate(extensions):
            btn = tk.Button(
                chord_buttons_frame, text=label,
                command=lambda v=value: self._on_extension_click(v),
                font=('Arial', 9, 'bold'),
                bg=self.widget_bg, fg=self.text_color,
                activebackground='#555555', activeforeground=self.text_color,
                relief='raised', bd=2,
                width=5, height=2
            )
            btn.grid(row=2, column=i, padx=2, pady=2)
            self.extension_buttons[value] = btn
        
        # Chord buttons title
        chord_title = tk.Label(chord_buttons_frame, text="Chord Quality", 
                              font=('Arial', 10, 'bold'),
                              bg=self.bg_color, fg=self.text_color)
        chord_title.grid(row=0, column=0, columnspan=4, pady=(0, 5))
        
        # Initialize chord selection state
        self.selected_quality = None  # None, 'dim', 'min', 'maj', 'sus'
        self.selected_extensions = set()  # Can contain '6', 'm7', 'M7', '9'
        
        # Create chord type buttons (top row)
        self.chord_type_buttons = {}
        chord_types = [('Dim', 'dim'), ('Min', 'min'), ('Maj', 'maj'), ('Sus', 'sus')]
        
        for i, (label, value) in enumerate(chord_types):
            btn = tk.Button(
                chord_buttons_frame, text=label,
                command=lambda v=value: self._on_chord_type_click(v),
                font=('Arial', 9, 'bold'),
                bg=self.widget_bg, fg=self.text_color,
                activebackground='#555555', activeforeground=self.text_color,
                relief='flat', bd=2,
                width=5, height=2
            )
            btn.grid(row=1, column=i, padx=2, pady=2)
            self.chord_type_buttons[value] = btn
        
        # Create extension buttons (bottom row)
        self.extension_buttons = {}
        extensions = [('11', '11'), ('m7', 'm7'), ('M7', 'M7'), ('9', '9')]
        
        for i, (label, value) in enumerate(extensions):
            btn = tk.Button(
                chord_buttons_frame, text=label,
                command=lambda v=value: self._on_extension_click(v),
                font=('Arial', 9, 'bold'),
                bg=self.widget_bg, fg=self.text_color,
                activebackground='#555555', activeforeground=self.text_color,
                relief='flat', bd=2,
                width=5, height=2
            )
            btn.grid(row=2, column=i, padx=2, pady=2)
            self.extension_buttons[value] = btn
    
    def _create_piano_keyboard(self, parent):
        """Create the piano keyboard interface for root note selection."""
        keyboard_frame = tk.Frame(parent, bg=self.bg_color)
        keyboard_frame.pack(side=tk.RIGHT, padx=20, fill=tk.BOTH, expand=True)
        
        # Keyboard title
        keyboard_title = tk.Label(keyboard_frame, text="Root Note", 
                                 font=('Arial', 10, 'bold'),
                                 bg=self.bg_color, fg=self.text_color)
        keyboard_title.pack(pady=(0, 10))
        
        # Piano keys container
        piano_container = tk.Frame(keyboard_frame, bg=self.bg_color)
        piano_container.pack(expand=True)
        
        # Create piano keys (one octave C to C)
        self.piano_keys = {}
        self.selected_root = None  # No default selection - user must press a key
        
        # White keys layout
        white_keys = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
        white_key_frame = tk.Frame(piano_container, bg=self.bg_color)
        white_key_frame.pack()
        
        for i, note in enumerate(white_keys):
            btn = tk.Button(
                white_key_frame, text=note,
                command=lambda n=note: self._on_root_note_click(n),
                font=('Arial', 12, 'bold'),
                bg='white', fg='black',
                activebackground='#e0e0e0',
                relief='raised', bd=3,
                width=4, height=8
            )
            btn.pack(side=tk.LEFT, padx=1)
            self.piano_keys[note] = btn
        
        # Add high C (octave higher)
        high_c_btn = tk.Button(
            white_key_frame, text="C",
            command=lambda: self._on_root_note_click('C8'),
            font=('Arial', 12, 'bold'),
            bg='white', fg='black',
            activebackground='#e0e0e0',
            relief='raised', bd=3,
            width=4, height=8
        )
        high_c_btn.pack(side=tk.LEFT, padx=1)
        self.piano_keys['C8'] = high_c_btn
        
        # Black keys layout (positioned over white keys)
        black_keys_layout = [
            ('C#', 0.5), ('D#', 1.5), ('F#', 3.5), ('G#', 4.5), ('A#', 5.5)
        ]
        
        black_key_frame = tk.Frame(piano_container, bg=self.bg_color)
        black_key_frame.pack()
        
        # Create spacer for black key positioning
        spacer_width = 4  # Same as white key width
        for note, position in black_keys_layout:
            # Create spacer frame to position black key
            spacer = tk.Frame(black_key_frame, bg=self.bg_color, 
                            width=int(spacer_width * position), height=1)
            spacer.pack(side=tk.LEFT)
            
            btn = tk.Button(
                black_key_frame, text=note,
                command=lambda n=note: self._on_root_note_click(n),
                font=('Arial', 10, 'bold'),
                bg='black', fg='white',
                activebackground='#333333',
                relief='raised', bd=2,
                width=3, height=5
            )
            btn.pack(side=tk.LEFT)
            self.piano_keys[note] = btn
        
        # No initial selection - user must press a key
        self._update_root_selection(None)
    
    def _on_root_note_click(self, note):
        """Handle piano key clicks for root note selection."""
        self.selected_root = note
        self._update_root_selection(note)
        self._update_chord_display()
        if self.is_playing:
            self._play_current_chord()
    
    def _update_root_selection(self, selected_note):
        """Update the visual selection of piano keys."""
        for note, btn in self.piano_keys.items():
            if note == selected_note and selected_note is not None:
                # Highlight selected key
                if '#' in note:  # Black key
                    btn.config(bg='#666666', fg='yellow')
                else:  # White key
                    btn.config(bg='#ffff99', fg='black')
            else:
                # Reset to default colors
                if '#' in note:  # Black key
                    btn.config(bg='black', fg='white')
                else:  # White key
                    btn.config(bg='white', fg='black')
    
    def _on_chord_type_click(self, chord_type):
        """Handle chord type button clicks."""
        # Toggle selection using core explorer
        current_quality = self.explorer.get_chord_quality()
        if current_quality == chord_type:
            self.explorer.set_chord_quality(None)
        else:
            self.explorer.set_chord_quality(chord_type)
        
        # Update button appearance
        self._update_chord_button_appearance()
    
    def _on_extension_click(self, extension):
        """Handle extension button clicks."""
        # Toggle extension using core explorer
        self.explorer.toggle_extension(extension)
        
        # Update button appearance
        self._update_chord_button_appearance()
    
    def _update_chord_button_appearance(self):
        """Update the visual appearance of chord buttons based on core explorer state."""
        # Get current state from core explorer
        current_quality = self.explorer.get_chord_quality()
        current_extensions = self.explorer.get_extensions()
        
        # Update chord type buttons
        for chord_type, btn in self.chord_type_buttons.items():
            if chord_type == current_quality:
                btn.config(bg='#4CAF50', fg='white')  # Selected - green
            else:
                btn.config(bg=self.widget_bg, fg=self.text_color)  # Default
        
        # Update extension buttons  
        for extension, btn in self.extension_buttons.items():
            if extension in current_extensions:
                btn.config(bg='#FF9800', fg='white')  # Selected - orange
            else:
                btn.config(bg=self.widget_bg, fg=self.text_color)  # Default
    
    def _update_chord_display(self):
        """Update the chord name and notes display using core explorer."""
        current_chord = self.explorer.get_current_chord()
        
        if not current_chord:
            self.chord_label.config(text="Press a note key")
            self.notes_label.config(text="G-H-J-K-L-;-' or Y-U-O-P-[")
            return
        
        # Get chord name and notes from core
        chord_name = self.explorer.get_chord_name()
        chord_notes = self.explorer.get_chord_notes()
        
        # Update labels
        self.chord_label.config(text=chord_name)
        notes_text = " - ".join(chord_notes) if chord_notes else ""
        self.notes_label.config(text=notes_text)
    
    def _get_current_chord_notes(self):
        """Get the notes for the currently selected chord."""
        if not self.selected_root:
            return []
            
        try:
            # Use the existing method that handles all the complexity
            chord = self._get_current_chord()
            return [str(note) for note in chord.notes]
        except Exception as e:
            # Fallback to simple chord if there's an error
            return [self.selected_root, 'E', 'G']
    
    def _play_current_chord(self):
        """Play the currently selected chord using existing player architecture."""
        if not self.is_playing:
            return
            
        if not self.selected_root:
            # No root selected, send silence
            self._send_silence_to_players()
            return
            
        try:
            # Use the existing update_chord method that handles the current UI state
            self.update_chord()
        except Exception as e:
            print(f"Error playing chord: {e}")
            # Send silence on error
            self._send_silence_to_players()
    
    def _send_silence_to_players(self):
        """Send silence/stop commands to all active players."""
        if not self.is_playing or not self.current_player:
            return
        
        # Cancel any ongoing strum timers first
        if hasattr(self, '_strum_timers'):
            for timer in self._strum_timers:
                timer.cancel()
            self._strum_timers = []
        
        if hasattr(self, '_midi_strum_timers'):
            for timer in self._midi_strum_timers:
                timer.cancel()
            self._midi_strum_timers = []
            
        try:
            self.current_player.play_chord(None)  # Unified silence command
        except Exception as e:
            print(f"Error sending silence: {e}")
    
    def _update_playback_state(self):
        """Update playback based on current key state - play chord or silence."""
        if not self.is_playing:
            return
            
        # Check if we have a valid chord (root note selected)
        if self.selected_root:
            self._play_current_chord()
        else:
            self._send_silence_to_players()
        
        # Initialize display
        self._update_chord_display()
    
    def _setup_keyboard_bindings(self):
        """Set up keyboard bindings for chord controls."""
        self.root.focus_set()  # Make sure window can receive key events
        
        # Bind press and release events for chord type keys
        for key, chord_type in self.chord_type_keys.items():
            self.root.bind(f'<KeyPress-{key}>', lambda e, k=key, ct=chord_type: self._on_key_press_chord_type(k, ct))
            self.root.bind(f'<KeyRelease-{key}>', lambda e, k=key, ct=chord_type: self._on_key_release_chord_type(k, ct))
            
        # Bind press and release events for extension keys
        for key, extension in self.extension_keys.items():
            self.root.bind(f'<KeyPress-{key}>', lambda e, k=key, ext=extension: self._on_key_press_extension(k, ext))
            self.root.bind(f'<KeyRelease-{key}>', lambda e, k=key, ext=extension: self._on_key_release_extension(k, ext))
            
        # Bind press and release events for note keys
        for key, note in self.note_keys.items():
            self.root.bind(f'<KeyPress-{key}>', lambda e, k=key, n=note: self._on_key_press_note(k, n))
            self.root.bind(f'<KeyRelease-{key}>', lambda e, k=key, n=note: self._on_key_release_note(k, n))
            
        # Bind focus events to handle window focus loss
        self.root.bind('<FocusOut>', self._on_focus_lost)
        self.root.bind('<FocusIn>', self._on_focus_gained)
    
    def _on_focus_lost(self, event):
        """Handle window losing focus - clear all key states using core explorer."""
        self.explorer.clear_keyboard_state()
        self._update_chord_button_appearance()
        self._update_piano_display()
    
    def _on_focus_gained(self, event):
        """Handle window gaining focus."""
        pass  # Nothing special needed
        self._update_chord_button_appearance()
        self._update_root_selection(None)
        self._update_chord_display()
        
        # Stop any playing notes
        if self.is_playing:
            self._send_silence_to_players()
    
    def _on_key_press_chord_type(self, key, chord_type):
        """Handle key press for chord type selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_press(key)
        if handled:
            self._update_chord_button_appearance()
    
    def _on_key_release_chord_type(self, key, chord_type):
        """Handle key release for chord type selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_release(key)
        if handled:
            self._update_chord_button_appearance()
    
    def _on_key_press_extension(self, key, extension):
        """Handle key press for extension selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_press(key)
        if handled:
            self._update_chord_button_appearance()
    
    def _on_key_release_extension(self, key, extension):
        """Handle key release for extension selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_release(key)
        if handled:
            self._update_chord_button_appearance()
    
    def _on_key_press_note(self, key, note):
        """Handle key press for root note selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_press(key)
        if handled:
            self._update_piano_display()
    
    def _on_key_release_note(self, key, note):
        """Handle key release for root note selection using core explorer."""
        # Delegate to core explorer
        handled = self.explorer.handle_key_release(key)
        if handled:
            self._update_piano_display()
    
    def _on_chord_change(self, value=None):
        """Handle changes to chord parameter knobs."""
        # Sync knob values with variables
        if hasattr(self, 'inversion_knob'):
            inversion_text = self.inversion_knob.get_value()
            inversion_index = self.inversions.index(inversion_text) if inversion_text in self.inversions else 0
            self.inversion_var.set(inversion_index)
            
        self._update_chord_display()
        if self.is_playing:
            self._play_current_chord()
        
        # Update button appearances
        for btn_type, button in self.chord_type_buttons.items():
            if btn_type == self.selected_quality:
                button.config(bg='#4CAF50', relief='sunken')  # Selected (green)
            else:
                button.config(bg=self.widget_bg, relief='raised')  # Unselected
        
        self.update_chord()
    
    def _format_frequency(self, freq):
        """Format frequency for display."""
        if freq >= 1000:
            return f"{freq/1000:.1f}kHz"
        else:
            return f"{int(freq)}Hz"
    
    def _on_audio_change(self, value=None):
        """Handle changes to audio parameter knobs."""
        # Sync knob values with variables
        if hasattr(self, 'waveform_knob'):
            self.waveform_var.set(self.waveform_knob.get_value())
        if hasattr(self, 'filter_knob'):
            self.filter_cutoff_var.set(float(self.filter_knob.get_value()))
        if hasattr(self, 'octave_knob'):
            self.octave_var.set(int(self.octave_knob.get_value()))
        if hasattr(self, 'strum_knob'):
            # Extract numeric value from "X.XXs" format
            strum_text = self.strum_knob.get_value()
            strum_value = float(strum_text.replace('s', ''))
            self.strum_var.set(strum_value)
            
        # Update player parameters if needed
        if (self.is_playing and self.playback_mode == PlaybackMode.AUDIO and 
            self.current_player and isinstance(self.current_player, AudioChordPlayer)):
            
            # Update octave
            octave_value = self.octave_var.get()
            # Adjust octave for high C (C8)
            if hasattr(self, 'high_octave_selected') and self.high_octave_selected:
                octave_value += 1
            self.current_player.set_base_octave(octave_value)
            
            # Update waveform
            if hasattr(self, 'waveform_var'):
                waveform_name = self.waveform_var.get()
                if waveform_name in self.waveforms:
                    waveform = self.waveforms[waveform_name]
                    self.current_player.set_waveform(waveform)
            
            # Update filter cutoff
            if hasattr(self, 'filter_cutoff_var'):
                # Convert filter knob value (0.1-1.0) to frequency in Hz (500-20000)
                filter_knob_value = self.filter_cutoff_var.get()
                filter_cutoff = 500 + (filter_knob_value * 19500)  # Map 0.1-1.0 to 500-20000 Hz
                self.current_player.set_filter_cutoff(filter_cutoff)
        
        # Update chord display and play if needed
        if self.is_playing:
            self._play_current_chord()
    
    def _get_strum_time(self) -> float:
        """Get the current strum time from the variable."""
        return self.strum_var.get()
    
    def _start_strum_sequence(self):
        """Start or restart the strum sequence for the current chord."""
        # Don't play if no root note is selected
        if not self.selected_root:
            return
            
        # Cancel any existing strum timers
        if hasattr(self, '_strum_timers'):
            for timer in self._strum_timers:
                timer.cancel()
        
        strum_time = self._get_strum_time()
        
        if strum_time == 0.0:
            # No strum - play full chord immediately
            self._play_full_chord()
            return
        
        try:
            # Get the full chord notes
            chord = self._get_current_chord()
            chord_notes = list(chord.notes)
        except Exception:
            # Can't generate chord, return silently
            return
        
        if not chord_notes:
            return
        
        self._strum_timers = []
        
        # Start with just the root note
        root_chord = Chord.from_notes([chord_notes[0]], bass_note=chord.bass_note)
        if self.current_player:
            self.current_player.play_chord(root_chord)
        
        # Schedule additional notes
        for i in range(1, len(chord_notes)):
            delay = strum_time * i
            notes_to_play = chord_notes[:i+1]  # Progressive subset
            partial_chord = Chord.from_notes(notes_to_play, bass_note=chord.bass_note)
            
            timer = threading.Timer(delay, lambda c=partial_chord: self.current_player.play_chord(c) if self.current_player else None)
            timer.start()
            self._strum_timers.append(timer)
    
    def _play_full_chord(self):
        """Play the complete chord without strum effect."""
        if not self.selected_root:
            return
        try:
            chord = self._get_current_chord()
            if self.current_player:
                self.current_player.play_chord(chord)
        except Exception:
            pass
    
    def _get_current_chord(self) -> 'Chord':
        """Get the current chord based on button and piano key settings."""
        # Get root note from selected piano key
        if not self.selected_root:
            raise ValueError("No root note selected")
            
        # Extract base note name (remove octave info like '8' from 'C8')
        if self.selected_root.endswith('8'):
            root_note = self.selected_root[:-1]  # Remove the '8' 
            self.high_octave_selected = True
        else:
            root_note = self.selected_root
            self.high_octave_selected = False
        
        # Map button selections to chord quality and extensions  
        quality = self._get_chord_quality_from_buttons()
        extensions, additions, omissions = self._get_extensions_from_buttons()
        
        # Create chord using immutable API
        try:
            from chordelia import Chord
            chord = Chord(
                root_note,
                quality,
                extensions=extensions,
                additions=additions,
                omissions=omissions
            )
        except Exception as e:
            print(f"Debug: root={root_note}, quality={quality}")
            print(f"Debug: extensions={extensions}, additions={additions}, omissions={omissions}")
            print(f"Debug: selected_quality={self.selected_quality}, selected_extensions={self.selected_extensions}")
            # Fallback to simple chord
            from chordelia import Chord
            chord = Chord(root_note, 'major')
        
        # Apply inversion from knob
        inversion_num = self.inversion_var.get()
        if inversion_num > 0:
            chord = chord.with_inversion(inversion_num)
        
        return chord
    
    def _get_chord_quality_from_buttons(self):
        """Map button selection to ChordQuality enum."""
        if self.selected_quality is None:
            return ChordQuality.MAJOR  # Default
        
        quality_map = {
            'dim': ChordQuality.DIMINISHED,
            'min': ChordQuality.MINOR,
            'maj': ChordQuality.MAJOR,
            'sus': ChordQuality.SUSPENDED_4
        }
        
        return quality_map.get(self.selected_quality, ChordQuality.MAJOR)
    
    def _get_extensions_from_buttons(self):
        """Map extension button selections to extension lists."""
        extensions = []
        additions = []
        omissions = []
        
        if '11' in self.selected_extensions:
            extensions.append(ChordExtension.ELEVENTH)
        
        if 'm7' in self.selected_extensions:
            extensions.append(ChordExtension.SEVENTH)
        
        if 'M7' in self.selected_extensions:
            extensions.append(ChordExtension.MAJOR_SEVENTH)
        
        if '9' in self.selected_extensions:
            extensions.append(ChordExtension.NINTH)
        
        return extensions, additions, omissions
    
    def update_chord(self):
        """Update the current chord based on button and piano key settings."""
        try:
            self.current_chord = self._get_current_chord()
            
            # Update display using new labels
            self.chord_label.config(text=self.current_chord.name)
            notes_text = " - ".join(str(note) for note in self.current_chord.notes)
            self.notes_label.config(text=notes_text)
            
            # Send to unified player interface
            if self.is_playing and self.current_player:
                if self.playback_mode == PlaybackMode.AUDIO:
                    self._start_strum_sequence()
                elif self.playback_mode == PlaybackMode.MIDI:
                    self._play_chord_on_midi()
            
        except Exception as e:
            print(f"Error creating chord: {e}")
            self.chord_label.config(text="Error")
            self.notes_label.config(text="Invalid chord combination")
            
            # Send silence to player on error
            if self.is_playing and self.current_player:
                self.current_player.play_chord(None)  # Unified silence
    
    def _play_chord_on_midi(self):
        """Play the current chord on MIDI output."""
        if not self.current_player or not self.selected_root:
            return
            
        try:
            chord = self._get_current_chord()
            
            # Get strum time for MIDI
            strum_time = self._get_strum_time()
            
            if strum_time == 0.0:
                # No strum - play full chord immediately
                self.current_player.play_chord(chord)
            else:
                # Implement strum effect for MIDI
                self._start_midi_strum_sequence(chord)
        except Exception as e:
            # Silently handle cases where no chord can be generated
            pass
    
    def _start_midi_strum_sequence(self, chord):
        """Start the MIDI strum sequence for the given chord."""
        # Cancel any existing MIDI strum timers
        if hasattr(self, '_midi_strum_timers'):
            for timer in self._midi_strum_timers:
                timer.cancel()
        
        strum_time = self._get_strum_time()
        chord_notes = list(chord.notes)
        
        if not chord_notes:
            return
        
        self._midi_strum_timers = []
        
        # Start with just the root note
        root_chord = Chord.from_notes([chord_notes[0]], bass_note=chord.bass_note)
        if self.current_player:
            self.current_player.play_chord(root_chord)
        
        # Schedule additional notes
        for i in range(1, len(chord_notes)):
            delay = strum_time * i
            notes_to_play = chord_notes[:i+1]  # Progressive subset
            partial_chord = Chord.from_notes(notes_to_play, bass_note=chord.bass_note)
            
            # Create a lambda with proper closure
            def play_partial_chord(c=partial_chord):
                if self.current_player and self.is_playing:
                    self.current_player.play_chord(c)
            
            timer = threading.Timer(delay, play_partial_chord)
            timer.start()
            self._midi_strum_timers.append(timer)
    
    def _on_mode_change(self):
        """Handle changes to playback mode selection."""
        new_mode = PlaybackMode(self.mode_var.get())
        
        # If mode hasn't actually changed, do nothing
        if new_mode == self.playback_mode:
            return
            
        # Stop current player if active
        if self.current_player and self.is_playing:
            self.current_player.stop()
            self.current_player = None
            self.is_playing = False
        
        # Update mode
        self.playback_mode = new_mode
        
        # Start new player with unified interface
        self._start_unified_playback()
    
    def _on_midi_port_change(self, event=None):
        """Handle MIDI port selection change."""
        if not MIDI_AVAILABLE:
            return
            
        selected_port = self.midi_port_var.get()
        print(f"MIDI port selected: {selected_port}")
        
        # Restart MIDI with new port (since we're always playing)
        if (self.playback_mode == PlaybackMode.MIDI and 
            self.current_player and isinstance(self.current_player, MIDIChordPlayer)):
            
            try:
                port_name = None if selected_port == "Default" else selected_port
                self.current_player.set_output_port(port_name)
                print(f"Switched MIDI output to: {selected_port}")
                
                # Play current chord to test connection
                if self.is_playing:
                    self._play_chord_on_midi()
                
            except Exception as e:
                print(f"Error switching MIDI port: {e}")
                messagebox.showerror("MIDI Port Error", 
                                   f"Failed to connect to MIDI port '{selected_port}':\n{e}")
    
    def _refresh_midi_ports(self):
        """Refresh the list of available MIDI ports."""
        if not MIDI_AVAILABLE:
            return
            
        try:
            # Get updated port list
            self.midi_ports = get_midi_ports()
            port_options = ["Default"] + self.midi_ports.get('output', [])
            
            # Update combobox
            current_selection = self.midi_port_var.get()
            self.midi_port_combo['values'] = port_options
            
            # Keep current selection if it still exists, otherwise reset to Default
            if current_selection not in port_options:
                self.midi_port_var.set("Default")
                
            print(f"MIDI ports refreshed. Available ports: {len(port_options)-1}")
            
        except Exception as e:
            print(f"Error refreshing MIDI ports: {e}")
            messagebox.showerror("MIDI Port Refresh Error", 
                               f"Failed to refresh MIDI ports:\n{e}")
    
    def auto_start_playback(self):
        """Automatically start MIDI playback on launch."""
        # Check if MIDI is available, fall back to audio
        if MIDI_AVAILABLE:
            mode = PlaybackMode.MIDI
        elif AUDIO_AVAILABLE:
            mode = PlaybackMode.AUDIO
        else:
            self._on_error("No playback options available")
            return
        
        # Start playback using the core explorer
        success = self.explorer.start_playback(mode)
        if success:
            print(f"Auto-started {mode.value} playback")
            # Update UI mode selection
            self.mode_var.set(mode.value)
            # Sync UI parameters with core
            self._sync_ui_to_core()
        else:
            print(f"Failed to auto-start {mode.value} playback")
    
    def _sync_ui_to_core(self):
        """Sync UI parameter controls with core explorer settings."""
        # Update knobs to reflect core state
        self.waveform_var.set(self.explorer.waveform_name)
        self.filter_cutoff_var.set(self.explorer.filter_cutoff)
        self.octave_var.set(self.explorer.base_octave)
        self.strum_var.set(self.explorer.strum_time)
        
        # Update MIDI port if available
        if hasattr(self, 'midi_port_var') and self.explorer.midi_port:
            self.midi_port_var.set(self.explorer.midi_port)
    
    def _start_unified_playback(self):
        """Start playback using unified interface."""
        try:
            if self.playback_mode == PlaybackMode.MIDI and MIDI_AVAILABLE:
                # Get selected MIDI port
                selected_port = getattr(self, 'midi_port_var', None)
                port_name = None
                if selected_port and selected_port.get() != "Default":
                    port_name = selected_port.get()
                
                octave_value = int(self.octave_knob.get_value())
                config = MIDIConfig(
                    base_octave=octave_value,
                    output_name=port_name,
                    channel=0,
                    velocity=64
                )
                
                self.current_player = MIDIChordPlayer(config)
                self.current_player.start()
                
                # Play current chord
                self._play_chord_on_midi()
                print(f"Started unified MIDI playback on port: {port_name or 'Default'}")
                
            elif self.playback_mode == PlaybackMode.AUDIO and AUDIO_AVAILABLE:
                # Get audio parameters
                waveform_name = self.waveform_var.get()
                waveform = self.waveforms.get(waveform_name, Waveform.SINE)
                
                # Convert filter knob value (0.1-1.0) to frequency in Hz (500-20000)
                filter_knob_value = self.filter_cutoff_var.get()
                filter_cutoff = 500 + (filter_knob_value * 19500)  # Map 0.1-1.0 to 500-20000 Hz
                
                octave_value = int(self.octave_knob.get_value())
                
                config = AudioConfig(
                    base_octave=octave_value,
                    waveform=waveform,
                    filter_cutoff=filter_cutoff
                )
                
                self.current_player = AudioChordPlayer(config)
                self.current_player.start()
                
                # Start strum sequence
                self._start_strum_sequence()
                print("Started unified audio playback")
                
            else:
                # Mode not available, try fallback
                if MIDI_AVAILABLE and self.playback_mode != PlaybackMode.MIDI:
                    print(f"{self.playback_mode.value} mode not available, falling back to MIDI")
                    self.mode_var.set(PlaybackMode.MIDI.value)
                    self.playback_mode = PlaybackMode.MIDI
                    return self._start_unified_playback()
                else:
                    print("No playback modes available")
                    return
            
            self.is_playing = True
            
        except Exception as e:
            print(f"Failed to start unified playback: {e}")
            self.is_playing = False
    
    def _stop_current_playback(self):
        """Stop current playback without updating UI buttons."""
        if not self.is_playing or not self.current_player:
            return
        
        try:
            self.current_player.stop()
            print(f"Stopped continuous chord playback ({self.playback_mode.value})")
        except Exception as e:
            print(f"Error stopping {self.playback_mode.value} playback: {e}")
        finally:
            self.current_player = None
            self.is_playing = False
        
        # Cancel any strum timers
        if hasattr(self, '_strum_timers'):
            for timer in self._strum_timers:
                timer.cancel()
            self._strum_timers = []
        
        # Cancel any MIDI strum timers
        if hasattr(self, '_midi_strum_timers'):
            for timer in self._midi_strum_timers:
                timer.cancel()
            self._midi_strum_timers = []
        
        if hasattr(self, 'stop_playback'):
            self.stop_playback.set()
    
    def run(self):
        """Start the application."""
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.root.mainloop()
    
    def _on_closing(self):
        """Handle application closing."""
        self._stop_current_playback()
        time.sleep(0.2)  # Give threads time to stop
        self.root.destroy()


def main():
    """Main entry point."""
    print("Starting Interactive Chord Explorer...")
    print("This example demonstrates:")
    print("- Immutable chord operations with copy-constructors")
    print("- Real-time audio feedback")
    print("- Interactive GUI controls")
    print()
    
    if not AUDIO_AVAILABLE:
        print("⚠️  Audio playback not available")
        print("   Install with: pip install chordelia[audio]")
        print("   GUI will still work for visual chord exploration")
        print()
    
    app = InteractiveChordExplorer()
    app.run()


if __name__ == "__main__":
    main()
