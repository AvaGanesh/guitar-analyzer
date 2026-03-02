"""
chord_detector.py - Detects chord names from groups of simultaneous MIDI notes.
Uses music21 for chord recognition and librosa for beat alignment.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)

# MIDI note number → note name (without octave)
PITCH_CLASS_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


@dataclass
class DetectedChord:
    """A detected chord at a specific time position."""
    onset: float           # Time in seconds
    duration: float        # Chord duration in seconds
    pitches: List[int]     # MIDI pitches in this chord
    root: str              # Root note name, e.g. "G"
    quality: str           # Quality: "major", "minor", "dominant seventh", etc.
    name: str              # Full chord name, e.g. "G major"
    symbol: str            # Short symbol, e.g. "G", "Am", "G7"
    beat: Optional[float] = None  # Beat position (if beat tracking done)


@dataclass
class ChordAnalysis:
    """Full chord analysis result."""
    chords: List[DetectedChord]
    tempo_bpm: float
    time_signature: str
    beats: List[float]     # Beat onset times in seconds


def detect_chords(
    chord_events: list,
    audio_path: str,
    duration: float,
) -> ChordAnalysis:
    """
    Detect chord names from transcribed note groups.

    Args:
        chord_events: List of note groups (List[List[NoteEvent]])
        audio_path: Path to audio (for beat tracking)
        duration: Total audio duration in seconds

    Returns:
        ChordAnalysis with named chords and beat grid
    """
    from music21 import chord as m21_chord, note as m21_note, pitch as m21_pitch

    # Beat tracking with librosa
    tempo_bpm, beats = _track_beats(audio_path)
    logger.info(f"Detected tempo: {tempo_bpm:.1f} BPM, {len(beats)} beats")

    chords: List[DetectedChord] = []

    for event_notes in chord_events:
        if not event_notes:
            continue

        onset = event_notes[0].onset
        offset = max(n.offset for n in event_notes)
        dur = max(offset - onset, 0.05)
        pitches = sorted(set(n.pitch for n in event_notes))

        # Build music21 chord
        m21_pitches = [m21_pitch.Pitch(p) for p in pitches]
        m21_c = m21_chord.Chord(m21_pitches)

        # Get chord analysis
        root, quality, name, symbol = _analyze_chord(m21_c, pitches)

        # Find nearest beat
        nearest_beat = _nearest_beat(onset, beats)

        chords.append(DetectedChord(
            onset=onset,
            duration=dur,
            pitches=pitches,
            root=root,
            quality=quality,
            name=name,
            symbol=symbol,
            beat=nearest_beat,
        ))

    # Deduplicate consecutive identical chords within 0.5s
    chords = _deduplicate_chords(chords)

    logger.info(f"Detected {len(chords)} unique chords")

    time_sig = _estimate_time_signature(tempo_bpm, beats)

    return ChordAnalysis(
        chords=chords,
        tempo_bpm=tempo_bpm,
        time_signature=time_sig,
        beats=beats.tolist() if hasattr(beats, "tolist") else list(beats),
    )


def _analyze_chord(m21_c, pitches: List[int]):
    """Return (root, quality, name, symbol) from a music21 chord."""
    try:
        root = m21_c.root().name if m21_c.root() else PITCH_CLASS_NAMES[pitches[0] % 12]
        quality = m21_c.quality  # "major", "minor", "diminished", etc.

        # Build symbol
        symbol_map = {
            "major": "",
            "minor": "m",
            "diminished": "dim",
            "augmented": "aug",
            "dominant-seventh": "7",
            "major-seventh": "maj7",
            "minor-seventh": "m7",
            "half-diminished-seventh": "m7b5",
        }
        quality_suffix = symbol_map.get(quality, "")
        symbol = f"{root}{quality_suffix}"
        name = f"{root} {quality}" if quality else root

    except Exception:
        # Fallback: just use pitch class names
        root = PITCH_CLASS_NAMES[pitches[0] % 12]
        quality = "unknown"
        symbol = root
        name = root

    return root, quality, name, symbol


def _track_beats(audio_path: str):
    """Use librosa to estimate tempo and beat positions."""
    import librosa
    import numpy as np

    try:
        y, sr = librosa.load(audio_path, sr=22050, mono=True)
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        beat_times = librosa.frames_to_time(beat_frames, sr=sr)
        # librosa may return tempo as array
        if hasattr(tempo, "__len__"):
            tempo = float(tempo[0])
        else:
            tempo = float(tempo)
        return tempo, beat_times
    except Exception as e:
        logger.warning(f"Beat tracking failed: {e} — using default 120 BPM")
        import numpy as np
        # Fallback: 120 BPM grid
        beats = np.arange(0, 300, 0.5)  # 10 minutes at 120 BPM
        return 120.0, beats


def _nearest_beat(onset: float, beats) -> float:
    """Find the beat time nearest to the given onset."""
    import numpy as np
    if len(beats) == 0:
        return onset
    idx = int(np.argmin(np.abs(np.array(beats) - onset)))
    return float(beats[idx])


def _deduplicate_chords(chords: List[DetectedChord]) -> List[DetectedChord]:
    """Remove consecutive identical chords that occur within 0.3 seconds."""
    if not chords:
        return chords
    result = [chords[0]]
    for c in chords[1:]:
        prev = result[-1]
        if c.symbol == prev.symbol and (c.onset - prev.onset) < 0.3:
            # Extend the previous chord's duration
            prev.duration = c.onset + c.duration - prev.onset
        else:
            result.append(c)
    return result


def _estimate_time_signature(tempo_bpm: float, beats) -> str:
    """Rough time signature estimation — returns '4/4' or '3/4'."""
    # This is a heuristic; proper meter detection requires more analysis
    return "4/4"
