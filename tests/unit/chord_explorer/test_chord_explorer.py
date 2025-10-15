import pytest
from chord_explorer.chord_explorer import ChordExplorer

def test_chord_explorer_basic():
    explorer = ChordExplorer()
    assert explorer is not None
    # Add more tests for chord logic, additions, etc.
