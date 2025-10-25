import time
import threading
import pytest
from chord_explorer.chord_explorer import ChordExplorer, ArpMode
from chordelia.notes import Note
from chordelia.chords import Chord


class FakeTimer:
    """Fake Timer that records the callback and allows manual triggering."""
    instances = []

    def __init__(self, interval, function, args=None, kwargs=None):
        self.interval = interval
        self.function = function
        self.args = args or []
        self.kwargs = kwargs or {}
        self._started = False
        FakeTimer.instances.append(self)

    def start(self):
        self._started = True

    def cancel(self):
        self._started = False

    def run(self):
        self.function(*self.args, **self.kwargs)


class MockPlayer:
    def __init__(self):
        self.play_calls = []

    def play_chord(self, chord):
        self.play_calls.append(chord)


def test_arpeggiator_up_mode(monkeypatch):
    # Replace threading.Timer with FakeTimer
    monkeypatch.setattr(threading, 'Timer', FakeTimer)

    explorer = ChordExplorer()
    player = MockPlayer()
    explorer.current_player = player
    explorer.is_playing = True

    # Create a 3-note chord
    notes = [Note('C4'), Note('E4'), Note('G4')]
    chord = Chord.from_notes(notes)
    explorer.current_chord = chord

    # Enable arp (time > 0) and set mode to UP
    explorer.set_arpeggiator(True, time=0.1, mode=ArpMode.UP)

    # First step played immediately
    assert len(player.play_calls) >= 1

    # There should be a FakeTimer scheduled for the next step
    assert FakeTimer.instances, "No timers scheduled"
    # Run the scheduled timer to simulate passage of time
    FakeTimer.instances[-1].run()

    # Now another play should have occurred
    assert len(player.play_calls) >= 2


def test_arpeggiator_up_down_mode(monkeypatch):
    monkeypatch.setattr(threading, 'Timer', FakeTimer)

    explorer = ChordExplorer()
    player = MockPlayer()
    explorer.current_player = player
    explorer.is_playing = True

    notes = [Note('C4'), Note('E4'), Note('G4'), Note('B4')]
    chord = Chord.from_notes(notes)
    explorer.current_chord = chord

    explorer.set_arpeggiator(True, time=0.1, mode=ArpMode.UP_DOWN)

    # first immediate play
    assert len(player.play_calls) >= 1
    # run a few scheduled steps
    for t in list(FakeTimer.instances):
        t.run()

    assert len(player.play_calls) >= 2

    # disable arp
    explorer.set_arpeggiator(False)
    # ensure timers cleared
    assert explorer._arp_timer is None


def test_arp_spans_multiple_octaves_up(monkeypatch):
    monkeypatch.setattr(threading, 'Timer', FakeTimer)

    explorer = ChordExplorer()
    player = MockPlayer()
    explorer.current_player = player
    explorer.is_playing = True

    notes = [Note('C4'), Note('E4'), Note('G4')]
    chord = Chord.from_notes(notes)
    explorer.current_chord = chord

    # Enable arp: UP mode across 2 octaves
    explorer.set_arpeggiator(True, time=0.05, mode=ArpMode.UP, octaves=2)

    # immediate first step
    assert len(player.play_calls) >= 1

    # Simulate a few timer-driven steps by invoking _arp_step directly
    for _ in range(6):
        explorer._arp_step(explorer.current_chord)

    # Stop arp
    explorer.set_arpeggiator(False)

    assert len(player.play_calls) >= 2

    # Build expected octave set: 4 and 5
    expected_octaves = {4, 5}
    for played in player.play_calls:
        if played is None:
            continue
        for note in played.notes:
            assert note.octave in expected_octaves


def test_arp_random_selects_from_pool(monkeypatch):
    monkeypatch.setattr(threading, 'Timer', FakeTimer)

    explorer = ChordExplorer()
    player = MockPlayer()
    explorer.current_player = player
    explorer.is_playing = True

    notes = [Note('C4'), Note('E4'), Note('G4')]
    chord = Chord.from_notes(notes)
    explorer.current_chord = chord

    explorer.set_arpeggiator(True, time=0.02, mode=ArpMode.RANDOM, octaves=3)

    # Simulate a number of arp steps directly
    for _ in range(10):
        explorer._arp_step(explorer.current_chord)

    explorer.set_arpeggiator(False)

    assert len(player.play_calls) > 0

    allowed_octaves = {4, 5, 6}
    for played in player.play_calls:
        if played is None:
            continue
        for note in played.notes:
            assert note.octave in allowed_octaves

