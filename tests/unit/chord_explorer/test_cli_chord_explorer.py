import pytest
from chord_explorer.cli_chord_explorer import main

def test_cli_main_runs(monkeypatch):
    # Simulate CLI args and test main entry
    monkeypatch.setattr('sys.argv', ['cli_chord_explorer.py', '--help'])
    try:
        main()
    except SystemExit:
        pass  # Expected for --help
