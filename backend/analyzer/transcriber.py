"""
transcriber.py - Transcribes guitar audio to MIDI notes using Spotify's basic-pitch.
Segments notes into chord/rhythm events and lead/single-note runs.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# Maximum time gap (seconds) for notes to be considered "simultaneous" (a chord)
CHORD_ONSET_TOLERANCE = 0.06  # 60 ms


@dataclass
class NoteEvent:
    """Represents a single transcribed note."""
    pitch: int          # MIDI pitch (0-127)
    onset: float        # Start time in seconds
    offset: float       # End time in seconds
    confidence: float   # Model confidence (0-1)
    is_chord: bool = False  # Whether this note is part of a chord

    @property
    def duration(self) -> float:
        return self.offset - self.onset

    @property
    def note_name(self) -> str:
        """Return note name like C4, G#3, etc."""
        note_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        octave = (self.pitch // 12) - 1
        name = note_names[self.pitch % 12]
        return f"{name}{octave}"


@dataclass
class TranscriptionResult:
    """Full transcription result with chord and lead streams."""
    all_notes: List[NoteEvent]
    chord_events: List[List[NoteEvent]]   # Groups of simultaneous notes (chords)
    lead_notes: List[NoteEvent]           # Single-note melody lines
    midi_path: str = ""
    duration: float = 0.0


def transcribe_audio(audio_path: str, output_dir: str) -> TranscriptionResult:
    """
    Transcribe guitar audio to notes using basic-pitch.

    Args:
        audio_path: Path to the guitar stem WAV file
        output_dir: Directory to save MIDI and analysis output

    Returns:
        TranscriptionResult with all note events segmented into chords and lead
    """
    from basic_pitch.inference import predict_and_save, predict
    from basic_pitch import ICASSP_2022_MODEL_PATH

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Running basic-pitch transcription on: {audio_path}")

    # Run basic-pitch prediction
    model_output, midi_data, note_events = predict(
        audio_path,
        ICASSP_2022_MODEL_PATH,
        onset_threshold=0.5,
        frame_threshold=0.3,
        minimum_note_length=58,     # ~60ms minimum note length
        minimum_frequency=82.4,     # E2 - lowest guitar note
        maximum_frequency=1318.5,   # E6 - highest guitar note
        melodia_trick=True,
    )

    # Save MIDI
    midi_path = str(output_dir / "transcription.mid")
    midi_data.write(midi_path)
    logger.info(f"MIDI saved to: {midi_path}")

    # Convert note events to NoteEvent dataclasses
    notes = []
    for note in note_events:
        # note_events: list of (start_time, end_time, pitch, amplitude, ...)
        if len(note) >= 4:
            start, end, pitch, amplitude = note[0], note[1], note[2], note[3]
        else:
            start, end, pitch = note[0], note[1], note[2]
            amplitude = 0.8

        notes.append(NoteEvent(
            pitch=int(pitch),
            onset=float(start),
            offset=float(end),
            confidence=float(amplitude),
        ))

    # Sort by onset time
    notes.sort(key=lambda n: n.onset)

    # Estimate audio duration
    duration = max((n.offset for n in notes), default=0.0)

    # Segment into chord events and lead notes
    chord_events, lead_notes = _segment_notes(notes)

    logger.info(
        f"Transcription complete: {len(notes)} notes, "
        f"{len(chord_events)} chord events, {len(lead_notes)} lead notes"
    )

    return TranscriptionResult(
        all_notes=notes,
        chord_events=chord_events,
        lead_notes=lead_notes,
        midi_path=midi_path,
        duration=duration,
    )


def _segment_notes(notes: List[NoteEvent]) -> Tuple[List[List[NoteEvent]], List[NoteEvent]]:
    """
    Split notes into chord groups (simultaneous notes) and lead runs (single notes).

    Algorithm:
    1. Group notes whose onsets are within CHORD_ONSET_TOLERANCE of each other
    2. Groups of 2+ notes → chord events
    3. Single isolated notes → lead notes
    """
    if not notes:
        return [], []

    chord_events: List[List[NoteEvent]] = []
    lead_notes: List[NoteEvent] = []

    # Group by onset proximity
    groups: List[List[NoteEvent]] = []
    current_group = [notes[0]]

    for note in notes[1:]:
        if note.onset - current_group[0].onset <= CHORD_ONSET_TOLERANCE:
            current_group.append(note)
        else:
            groups.append(current_group)
            current_group = [note]
    groups.append(current_group)

    for group in groups:
        if len(group) >= 2:
            # Mark as chord notes
            for n in group:
                n.is_chord = True
            chord_events.append(group)
        else:
            lead_notes.append(group[0])

    return chord_events, lead_notes
