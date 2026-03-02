"""
notation.py - Generates staff notation (PNG via LilyPond) and ASCII guitar tablature.
"""

import logging
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

# Standard guitar tuning: string 1 (high E) to string 6 (low E)
# MIDI pitches for open strings
GUITAR_OPEN_STRINGS = [64, 59, 55, 50, 45, 40]  # E4 B3 G3 D3 A2 E2
GUITAR_STRING_NAMES = ["e", "B", "G", "D", "A", "E"]
MAX_FRET = 17  # Reasonable fret limit


@dataclass
class NotationResult:
    """Output of notation generation."""
    chord_staff_png: Optional[str] = None   # Path to chord staff PNG
    lead_staff_png: Optional[str] = None    # Path to lead melody staff PNG
    chord_tab: str = ""                     # ASCII chord tab
    lead_tab: str = ""                      # ASCII lead tab
    lilypond_available: bool = True


def generate_notation(
    chord_analysis,          # ChordAnalysis from chord_detector
    transcription,           # TranscriptionResult from transcriber
    output_dir: str,
) -> NotationResult:
    """
    Generate staff notation PNGs and ASCII guitar tabs.

    Args:
        chord_analysis: ChordAnalysis with detected chords
        transcription: TranscriptionResult with lead notes
        output_dir: Directory to write PNG and text files

    Returns:
        NotationResult with file paths and tab text
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    result = NotationResult()
    lilypond_bin = shutil.which("lilypond")
    result.lilypond_available = lilypond_bin is not None

    # --- CHORD STAFF ---
    if chord_analysis.chords:
        chord_ly = _build_chord_lilypond(chord_analysis)
        chord_ly_path = output_dir / "chord_staff.ly"
        chord_ly_path.write_text(chord_ly)

        if lilypond_bin:
            chord_png = _render_lilypond(str(chord_ly_path), output_dir, "chord_staff")
            result.chord_staff_png = chord_png
        else:
            logger.warning("LilyPond not found — skipping staff PNG for chords")

        result.chord_tab = _build_chord_tab(chord_analysis)

    # --- LEAD STAFF ---
    if transcription.lead_notes:
        lead_ly = _build_lead_lilypond(transcription, chord_analysis)
        lead_ly_path = output_dir / "lead_staff.ly"
        lead_ly_path.write_text(lead_ly)

        if lilypond_bin:
            lead_png = _render_lilypond(str(lead_ly_path), output_dir, "lead_staff")
            result.lead_staff_png = lead_png
        else:
            logger.warning("LilyPond not found — skipping staff PNG for lead")

        result.lead_tab = _build_lead_tab(transcription)

    return result


# ---------------------------------------------------------------------------
# LilyPond generation
# ---------------------------------------------------------------------------

def _build_chord_lilypond(chord_analysis) -> str:
    """Build a LilyPond source for the chord rhythm chart."""
    tempo = int(chord_analysis.tempo_bpm)
    lines = [
        r'\version "2.24.0"',
        r'\header { title = "Guitar — Chord Chart" tagline = "" }',
        r'\score {',
        r'  \new ChordNames {',
        r'    \chordmode {',
    ]

    for chord in chord_analysis.chords[:40]:  # Limit output length
        dur_beats = max(1, round(chord.duration * (chord_analysis.tempo_bpm / 60)))
        dur_beats = min(dur_beats, 4)
        # LilyPond chord mode: c1 = whole note C major, c2 = half note, etc.
        ly_dur = {4: "1", 2: "2", 1: "4"}.get(dur_beats, "4")
        root_ly = chord.root.lower().replace("#", "is").replace("b", "es")
        quality_ly = _quality_to_lilypond(chord.quality)
        lines.append(f"      {root_ly}{ly_dur}{quality_ly}")

    lines += [
        r"    }",
        r"  }",
        r"}",
    ]
    return "\n".join(lines)


def _build_lead_lilypond(transcription, chord_analysis) -> str:
    """Build a LilyPond source for the lead melody."""
    tempo = int(chord_analysis.tempo_bpm)
    lines = [
        r'\version "2.24.0"',
        r'\header { title = "Guitar — Lead Melody" tagline = "" }',
        f'\\score {{',
        f'  \\new Staff {{',
        f'    \\clef "treble_8"',
        f'    \\tempo 4 = {tempo}',
        f'    \\relative c {{',
    ]

    notes_ly = []
    for note in transcription.lead_notes[:80]:  # Limit to first 80 lead notes
        ly_note = _midi_to_lilypond(note.pitch)
        dur_64 = max(1, round(note.duration * (tempo / 60) * 16))
        ly_dur = _duration_to_lilypond(dur_64)
        notes_ly.append(f"{ly_note}{ly_dur}")

    lines.append("      " + " ".join(notes_ly))
    lines += [
        r"    }",
        r"  }",
        r"}",
    ]
    return "\n".join(lines)


def _render_lilypond(ly_path: str, output_dir: Path, base_name: str) -> Optional[str]:
    """Run lilypond to generate PNG from .ly file."""
    try:
        cmd = [
            "lilypond",
            "--png",
            "-dresolution=150",
            f"--output={output_dir / base_name}",
            ly_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            logger.error(f"LilyPond error: {result.stderr}")
            return None

        png_path = output_dir / f"{base_name}.png"
        if png_path.exists():
            logger.info(f"Staff PNG generated: {png_path}")
            return str(png_path)

        # LilyPond may create page-numbered files like base_name-1.png
        for f in output_dir.glob(f"{base_name}*.png"):
            return str(f)

    except subprocess.TimeoutExpired:
        logger.error("LilyPond timed out")
    except Exception as e:
        logger.error(f"LilyPond rendering failed: {e}")
    return None


# ---------------------------------------------------------------------------
# ASCII Tab generation
# ---------------------------------------------------------------------------

def _build_chord_tab(chord_analysis) -> str:
    """Generate ASCII guitar tab for chords."""
    lines: List[str] = []
    lines.append("GUITAR CHORD TAB")
    lines.append(f"Tempo: {chord_analysis.tempo_bpm:.0f} BPM  Time: {chord_analysis.time_signature}")
    lines.append("")

    # Group chords into rows of 4
    chords = chord_analysis.chords[:32]
    for i in range(0, len(chords), 4):
        batch = chords[i:i+4]
        # Build 6-line tab staff
        staff = [["", "", "", "", "", ""] for _ in range(len(batch))]

        for ci, chord in enumerate(batch):
            frets = _chord_to_frets(chord.pitches)
            for si, fret in enumerate(frets):
                staff[ci][si] = str(fret) if fret >= 0 else "x"

        # Print chord names above
        header = "  ".join(f"{c.symbol:<8}" for c in batch)
        lines.append(header)

        # Print tab staff (6 strings)
        string_labels = ["e", "B", "G", "D", "A", "E"]
        for si in range(6):
            row = "|".join(f"{staff[ci][si]:^4}" for ci in range(len(batch)))
            lines.append(f"{string_labels[si]}|{row}|")

        lines.append("")

    return "\n".join(lines)


def _build_lead_tab(transcription) -> str:
    """Generate ASCII guitar tab for lead notes."""
    notes = transcription.lead_notes[:120]
    if not notes:
        return "No lead notes detected."

    lines = []
    lines.append("GUITAR LEAD TAB")
    lines.append("")

    # Build 6-string tab staff
    # Each note gets a column; group into rows of 16
    for row_start in range(0, len(notes), 16):
        row_notes = notes[row_start:row_start + 16]
        string_labels = ["e", "B", "G", "D", "A", "E"]
        tab_rows = [[] for _ in range(6)]

        for note in row_notes:
            string_idx, fret = _note_to_string_fret(note.pitch)
            for si in range(6):
                if si == string_idx:
                    tab_rows[si].append(str(fret))
                else:
                    tab_rows[si].append("-")

        for si in range(6):
            row_str = "-".join(f"{v:>2}" for v in tab_rows[si])
            lines.append(f"{string_labels[si]}|-{row_str}-|")
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _note_to_string_fret(midi_pitch: int):
    """Find best string/fret for a MIDI pitch in standard guitar tuning."""
    best_string = 0
    best_fret = 0
    min_fret = 999

    for si, open_midi in enumerate(GUITAR_OPEN_STRINGS):
        fret = midi_pitch - open_midi
        if 0 <= fret <= MAX_FRET:
            if fret < min_fret:
                min_fret = fret
                best_string = si
                best_fret = fret

    if min_fret == 999:
        # Clamp to closest
        return 0, max(0, min(MAX_FRET, midi_pitch - GUITAR_OPEN_STRINGS[0]))

    return best_string, best_fret


def _chord_to_frets(pitches: List[int]) -> List[int]:
    """
    Map chord pitches to guitar string frets.
    Returns list of 6 fret numbers (-1 = muted).
    """
    fret_map = [-1] * 6  # 6 strings, all muted by default

    # Sort pitches low to high
    pitches_sorted = sorted(pitches)

    # Assign each pitch to the lowest available string
    used_strings = set()
    for pitch in reversed(pitches_sorted):  # high strings first
        for si, open_midi in enumerate(GUITAR_OPEN_STRINGS):
            if si in used_strings:
                continue
            fret = pitch - open_midi
            if 0 <= fret <= MAX_FRET:
                fret_map[si] = fret
                used_strings.add(si)
                break

    return fret_map


def _midi_to_lilypond(midi_pitch: int) -> str:
    """Convert MIDI pitch to LilyPond note name."""
    note_names = ["c", "cis", "d", "dis", "e", "f", "fis", "g", "gis", "a", "ais", "b"]
    octave = (midi_pitch // 12) - 1
    name = note_names[midi_pitch % 12]
    # LilyPond relative: no octave markers needed in relative mode
    return name


def _duration_to_lilypond(dur_64: int) -> str:
    """Approximate duration in 64th-note units to LilyPond duration string."""
    # Common durations
    table = [(64, "1"), (48, "2."), (32, "2"), (24, "4."), (16, "4"),
             (12, "8."), (8, "8"), (6, "16."), (4, "16"), (2, "32"), (1, "64")]
    for threshold, ly in table:
        if dur_64 >= threshold:
            return ly
    return "16"


def _quality_to_lilypond(quality: str) -> str:
    """Convert music21 chord quality to LilyPond chordmode modifier."""
    quality_map = {
        "major": "",
        "minor": ":m",
        "diminished": ":dim",
        "augmented": ":aug",
        "dominant-seventh": ":7",
        "major-seventh": ":maj7",
        "minor-seventh": ":m7",
        "half-diminished-seventh": ":m7.5-",
        "unknown": "",
    }
    return quality_map.get(quality, "")
