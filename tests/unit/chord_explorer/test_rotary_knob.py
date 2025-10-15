import pytest
import tkinter as tk
from chord_explorer.gui.rotary_knob import RotaryKnob

def test_rotary_knob_basic():
    root = tk.Tk()
    knob = RotaryKnob(root, 'Test', ['A', 'B', 'C'], default_index=1)
    assert knob.get_value() == 'B'
    knob.set_value('C')
    assert knob.get_value() == 'C'
    root.destroy()
