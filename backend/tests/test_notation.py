"""
test_notation.py - Tests for ASCII tab generation and LilyPond helper functions.
"""

import pytest
from analyzer.notation import (
    _note_to_string_fret,
    _midi_to_lilypond,
    _duration_to_lilypond,
    _quality_to_lilypond,
    _build_lead_tab,
)


class TestNoteToStringFret:
    def test_open_e_low(self):
        """MIDI 40 = E2 = open low E string (string 5, fret 0)"""
        string, fret = _note_to_string_fret(40)
        assert fret == 0

    def test_a_on_fifth_string(self):
        """MIDI 45 = A2 = open A string"""
        string, fret = _note_to_string_fret(45)
        assert fret == 0

    def test_fretted_note(self):
        """MIDI 41 = F2 = low E string fret 1"""
        string, fret = _note_to_string_fret(41)
        assert fret == 1

    def test_open_high_e(self):
        """MIDI 64 = E4 = open high e string"""
        string, fret = _note_to_string_fret(64)
        # Should find fret 0 on high E string (index 0)
        assert fret == 0


class TestMidiToLilypond:
    def test_c4(self):
        assert _midi_to_lilypond(60) == "c"

    def test_c_sharp(self):
        assert _midi_to_lilypond(61) == "cis"

    def test_g(self):
        assert _midi_to_lilypond(67) == "g"

    def test_b(self):
        assert _midi_to_lilypond(71) == "b"


class TestDurationToLilypond:
    def test_whole_note(self):
        assert _duration_to_lilypond(64) == "1"

    def test_half_note(self):
        assert _duration_to_lilypond(32) == "2"

    def test_quarter_note(self):
        assert _duration_to_lilypond(16) == "4"

    def test_eighth_note(self):
        assert _duration_to_lilypond(8) == "8"


class TestQualityToLilypond:
    def test_major(self):
        assert _quality_to_lilypond("major") == ""

    def test_minor(self):
        assert _quality_to_lilypond("minor") == ":m"

    def test_seventh(self):
        assert _quality_to_lilypond("dominant-seventh") == ":7"

    def test_unknown(self):
        assert _quality_to_lilypond("unknown") == ""


class TestBuildLeadTab:
    def test_empty_transcription(self):
        from types import SimpleNamespace
        transcription = SimpleNamespace(lead_notes=[])
        result = _build_lead_tab(transcription)
        assert "No lead notes" in result

    def test_creates_six_string_tab(self):
        from types import SimpleNamespace
        notes = [
            SimpleNamespace(pitch=64, onset=0.0, offset=0.2, confidence=0.9),
            SimpleNamespace(pitch=66, onset=0.25, offset=0.45, confidence=0.9),
        ]
        transcription = SimpleNamespace(lead_notes=notes)
        result = _build_lead_tab(transcription)
        # Should have 6 string lines
        lines = result.strip().split('\n')
        # Count lines starting with string labels
        tab_lines = [l for l in lines if l and l[0] in 'eBGDAe']
        assert len(tab_lines) == 6
