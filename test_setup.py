#!/usr/bin/env python3
"""
Test script to verify the chord_explorer module imports work correctly.
"""

import sys
import os

try:
    from chord_explorer.chord_explorer import ChordExplorer, PlaybackMode
    from chord_explorer.playback_interface import ChordPlayer
    from chord_explorer.playback_adapters import AudioChordPlayer, MIDIChordPlayer
    print("✓ All chord_explorer modules imported successfully!")
    
    # Test creating a ChordExplorer instance
    explorer = ChordExplorer()
    print("✓ ChordExplorer instance created successfully!")
    
except ImportError as e:
    print(f"✗ Import failed: {e}")
    sys.exit(1)

print("All tests passed! The chord_explorer package is set up correctly.")
