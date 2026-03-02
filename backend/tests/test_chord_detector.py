"""
test_chord_detector.py - Tests for chord detection logic.
"""

import pytest
from analyzer.chord_detector import (
    DetectedChord,
    _analyze_chord,
    _chord_to_frets_helper,
)


def make_chord_event(pitches: list[int], onset: float = 0.0, dur: float = 0.5):
    """Helper: build a mock chord event (list of NoteEvent-like objects)."""
    from types import SimpleNamespace
    return [
        SimpleNamespace(pitch=p, onset=onset, offset=onset + dur, confidence=0.9)
        for p in pitches
    ]


class TestAnalyzeChord:
    def test_e_major(self):
        """E, G#, B → E major"""
        from music21 import chord as m21_chord, pitch as m21_pitch
        pitches = [52, 56, 59]  # E3, G#3, B3
        m21_pitches = [m21_pitch.Pitch(p) for p in pitches]
        m21_c = m21_chord.Chord(m21_pitches)
        root, quality, name, symbol = _analyze_chord(m21_c, pitches)
        assert root == "E"
        assert quality in ("major", "")
        assert symbol.startswith("E")

    def test_a_minor(self):
        """A, C, E → A minor"""
        from music21 import chord as m21_chord, pitch as m21_pitch
        pitches = [57, 60, 64]  # A3, C4, E4
        m21_pitches = [m21_pitch.Pitch(p) for p in pitches]
        m21_c = m21_chord.Chord(m21_pitches)
        root, quality, name, symbol = _analyze_chord(m21_c, pitches)
        assert root == "A"
        assert quality == "minor"
        assert "m" in symbol or symbol == "Am"

    def test_g_major(self):
        """G, B, D → G major"""
        from music21 import chord as m21_chord, pitch as m21_pitch
        pitches = [55, 59, 62]  # G3, B3, D4
        m21_pitches = [m21_pitch.Pitch(p) for p in pitches]
        m21_c = m21_chord.Chord(m21_pitches)
        root, quality, name, symbol = _analyze_chord(m21_c, pitches)
        assert root == "G"
        assert quality in ("major", "")


class TestNoteSegmentation:
    def test_simultaneous_notes_form_chord(self):
        from analyzer.transcriber import _segment_notes, NoteEvent
        notes = [
            NoteEvent(pitch=64, onset=0.0, offset=0.5, confidence=0.9),  # E4
            NoteEvent(pitch=68, onset=0.03, offset=0.5, confidence=0.9), # G#4 (30ms after)
            NoteEvent(pitch=71, onset=0.05, offset=0.5, confidence=0.9), # B4 (50ms after)
        ]
        chords, lead = _segment_notes(notes)
        assert len(chords) == 1
        assert len(lead) == 0
        assert len(chords[0]) == 3

    def test_sequential_notes_are_lead(self):
        from analyzer.transcriber import _segment_notes, NoteEvent
        notes = [
            NoteEvent(pitch=64, onset=0.0,  offset=0.2, confidence=0.9),
            NoteEvent(pitch=66, onset=0.25, offset=0.45, confidence=0.9),
            NoteEvent(pitch=68, onset=0.5,  offset=0.7, confidence=0.9),
        ]
        chords, lead = _segment_notes(notes)
        assert len(chords) == 0
        assert len(lead) == 3

    def test_mixed_notes(self):
        from analyzer.transcriber import _segment_notes, NoteEvent
        notes = [
            # Chord at t=0
            NoteEvent(pitch=64, onset=0.0,  offset=0.5, confidence=0.9),
            NoteEvent(pitch=68, onset=0.02, offset=0.5, confidence=0.9),
            # Lead note at t=0.6
            NoteEvent(pitch=60, onset=0.6,  offset=0.8, confidence=0.9),
        ]
        chords, lead = _segment_notes(notes)
        assert len(chords) == 1
        assert len(lead) == 1
