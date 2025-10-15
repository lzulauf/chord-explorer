import pytest
import tkinter as tk
from chord_explorer.gui_chord_explorer import InteractiveChordExplorer

def test_gui_initializes():
    app = InteractiveChordExplorer()
    assert isinstance(app.root, tk.Tk)
