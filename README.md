# Chord Explorer

Interactive chord exploration tools built on chordelia.

This package provides command-line and interactive tools for exploring music theory, chords, and scales.

## Installation

```bash
cd chord_explorer
uv sync
```

## Features

- Interactive command-line chord explorer
- Real-time keyboard input for chord exploration
- MIDI playback integration
- Playback adapters for various audio backends

## Usage

After installation, you can run the command-line chord explorer:

```bash
# Using console scripts (after pip/uv install)
chord-explorer-cli

# Or directly with Python
python -m chord_explorer
```

For the GUI version:

```bash  
# Using console scripts (after pip/uv install)
chord-explorer-gui

# Or directly with Python
python -m chord_explorer.interactive_chord_explorer
```

## Development

This project depends on chordelia as an editable installation from the parent directory.
