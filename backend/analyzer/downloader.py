"""
downloader.py - Downloads audio from a YouTube URL using yt-dlp.
Returns the path to the downloaded WAV file.
"""

import os
import logging
from pathlib import Path
import yt_dlp

logger = logging.getLogger(__name__)


def download_audio(url: str, output_dir: str) -> str:
    """
    Download audio from a YouTube URL and convert to WAV.

    Args:
        url: YouTube video URL
        output_dir: Directory to save the downloaded audio

    Returns:
        Path to the downloaded WAV file
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Template: save as 'audio.wav' in the output dir
    outtmpl = str(output_path / "audio.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "0",  # lossless
            }
        ],
        "postprocessor_args": [
            "-ar", "44100",    # 44.1kHz sample rate
            "-ac", "2",        # stereo
        ],
        "prefer_ffmpeg": True,
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        logger.info(f"Downloading audio from: {url}")
        info = ydl.extract_info(url, download=True)
        title = info.get("title", "Unknown")
        duration = info.get("duration", 0)
        logger.info(f"Downloaded: '{title}' ({duration}s)")

    wav_path = str(output_path / "audio.wav")
    if not os.path.exists(wav_path):
        raise FileNotFoundError(f"Expected WAV file not found at: {wav_path}")

    return wav_path, {
        "title": title,
        "duration": duration,
        "uploader": info.get("uploader", "Unknown"),
        "thumbnail": info.get("thumbnail", ""),
    }
