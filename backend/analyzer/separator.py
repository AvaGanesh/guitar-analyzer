"""
separator.py - Isolates guitar stem from a mixed audio file using Demucs.
"""

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def separate_guitar(audio_path: str, output_dir: str) -> str:
    """
    Run Demucs source separation to extract guitar/other stem.

    Demucs 'htdemucs_ft' model separates audio into: drums, bass, vocals, other.
    The 'other' stem typically contains guitar, keyboards, etc.

    Args:
        audio_path: Path to the input WAV file
        output_dir: Directory to write separated stems

    Returns:
        Path to the isolated guitar/other stem WAV file
    """
    import subprocess
    import shutil

    audio_path = Path(audio_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Running Demucs on: {audio_path}")

    # Use the fine-tuned htdemucs model for best quality
    # --two-stems other gives us guitars+keys vs. drums+bass+vocals
    cmd = [
        "python", "-m", "demucs",
        "--model", "htdemucs_ft",
        "--two-stems", "other",
        "--out", str(output_dir),
        str(audio_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.warning(f"Demucs stderr: {result.stderr}")
        # Fall back to full model (no two-stems) if two-stems fails
        logger.info("Falling back to full Demucs separation...")
        cmd_fallback = [
            "python", "-m", "demucs",
            "--model", "htdemucs",
            "--out", str(output_dir),
            str(audio_path),
        ]
        result2 = subprocess.run(cmd_fallback, capture_output=True, text=True)
        if result2.returncode != 0:
            raise RuntimeError(
                f"Demucs separation failed: {result2.stderr}\n{result2.stdout}"
            )
        # Find 'other' stem from full separation
        stem_path = _find_stem(output_dir, audio_path.stem, "other")
    else:
        # two-stems mode produces: no_other.wav (vocals+drums+bass) and other.wav
        stem_path = _find_stem(output_dir, audio_path.stem, "other")

    if not stem_path or not stem_path.exists():
        logger.warning("Could not find 'other' stem; using original audio")
        # Copy the original as fallback
        fallback = output_dir / "guitar_stem.wav"
        shutil.copy(str(audio_path), str(fallback))
        return str(fallback)

    # Rename to guitar_stem.wav for clarity
    guitar_stem = output_dir / "guitar_stem.wav"
    if stem_path != guitar_stem:
        shutil.copy(str(stem_path), str(guitar_stem))

    logger.info(f"Guitar stem saved: {guitar_stem}")
    return str(guitar_stem)


def _find_stem(output_dir: Path, track_name: str, stem_name: str) -> Path | None:
    """
    Walk the Demucs output directory structure to find a specific stem WAV.
    Demucs creates: output_dir / model_name / track_name / stem_name.wav
    """
    for root, dirs, files in os.walk(output_dir):
        for fname in files:
            if fname == f"{stem_name}.wav":
                return Path(root) / fname
    return None
