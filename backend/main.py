"""
main.py - FastAPI backend for the Guitar Analyzer tool.

Endpoints:
  POST /api/analyze        → start analysis job, returns { job_id }
  GET  /api/stream/{job_id} → SSE progress stream
  GET  /api/results/{job_id} → final JSON results with base64 PNGs + tabs
  GET  /api/files/{job_id}/{filename} → serve generated files
"""

import asyncio
import base64
import logging
import os
import tempfile
import uuid
from enum import Enum
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Guitar Analyzer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory job store
# ---------------------------------------------------------------------------

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


class Job:
    def __init__(self, job_id: str, url: str, work_dir: str):
        self.job_id = job_id
        self.url = url
        self.work_dir = work_dir
        self.status = JobStatus.PENDING
        self.progress_queue: asyncio.Queue = asyncio.Queue()
        self.result: Optional[dict] = None
        self.error: Optional[str] = None


_jobs: dict[str, Job] = {}

# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    url: str


class AnalyzeResponse(BaseModel):
    job_id: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    """Start an analysis job for the given YouTube URL."""
    job_id = str(uuid.uuid4())
    work_dir = os.path.join(tempfile.gettempdir(), "guitar_analyzer", job_id)
    os.makedirs(work_dir, exist_ok=True)

    job = Job(job_id=job_id, url=req.url, work_dir=work_dir)
    _jobs[job_id] = job

    background_tasks.add_task(_run_analysis, job)
    logger.info(f"Started job {job_id} for URL: {req.url}")
    return AnalyzeResponse(job_id=job_id)


@app.get("/api/stream/{job_id}")
async def stream_progress(job_id: str):
    """SSE endpoint — streams progress events for a running job."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        while True:
            try:
                event = await asyncio.wait_for(job.progress_queue.get(), timeout=30)
                yield {"data": event}
                if event.startswith('{"stage":"done"') or event.startswith('{"stage":"error"'):
                    break
            except asyncio.TimeoutError:
                # Send keepalive ping
                yield {"data": '{"stage":"ping"}'}
                if job.status in (JobStatus.DONE, JobStatus.ERROR):
                    break

    return EventSourceResponse(event_generator())


@app.get("/api/results/{job_id}")
async def get_results(job_id: str):
    """Return the final analysis result (chords, tabs, base64 PNGs)."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status == JobStatus.ERROR:
        raise HTTPException(status_code=500, detail=job.error)
    if job.status != JobStatus.DONE:
        raise HTTPException(status_code=202, detail="Job still running")
    return job.result


@app.get("/api/files/{job_id}/{filename}")
async def serve_file(job_id: str, filename: str):
    """Serve a generated file (PNG, MIDI, etc.) from the job's work directory."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    filepath = Path(job.work_dir) / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(filepath))


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Background analysis pipeline
# ---------------------------------------------------------------------------

async def _run_analysis(job: Job):
    """Run the full guitar analysis pipeline in a background thread."""
    import json
    loop = asyncio.get_event_loop()

    async def emit(stage: str, message: str, percent: int):
        event = json.dumps({"stage": stage, "message": message, "percent": percent})
        await job.progress_queue.put(event)

    job.status = JobStatus.RUNNING

    try:
        await emit("download", "Downloading audio from YouTube...", 5)

        # 1. Download
        wav_path, meta = await loop.run_in_executor(
            None, _download, job.url, job.work_dir
        )
        await emit("download", f"Downloaded: {meta['title']}", 20)

        # 2. Separate
        await emit("separate", "Isolating guitar stem (Demucs)...", 25)
        guitar_path = await loop.run_in_executor(
            None, _separate, wav_path, job.work_dir
        )
        await emit("separate", "Guitar stem extracted", 45)

        # 3. Transcribe
        await emit("transcribe", "Transcribing notes (basic-pitch)...", 50)
        transcription = await loop.run_in_executor(
            None, _transcribe, guitar_path, job.work_dir
        )
        note_count = len(transcription.all_notes)
        await emit("transcribe", f"Transcribed {note_count} notes", 65)

        # 4. Detect chords
        await emit("chords", "Detecting chords and beat grid...", 70)
        chord_analysis = await loop.run_in_executor(
            None, _detect_chords, transcription, guitar_path
        )
        await emit("chords", f"Found {len(chord_analysis.chords)} chords at {chord_analysis.tempo_bpm:.0f} BPM", 80)

        # 5. Generate notation
        await emit("notation", "Generating staff notation and tabs...", 85)
        notation = await loop.run_in_executor(
            None, _generate_notation, chord_analysis, transcription, job.work_dir
        )
        await emit("notation", "Notation complete", 95)

        # Build result payload
        result = {
            "meta": meta,
            "tempo_bpm": chord_analysis.tempo_bpm,
            "time_signature": chord_analysis.time_signature,
            "chords": [
                {
                    "onset": c.onset,
                    "duration": c.duration,
                    "symbol": c.symbol,
                    "root": c.root,
                    "quality": c.quality,
                    "beat": c.beat,
                }
                for c in chord_analysis.chords
            ],
            "chord_tab": notation.chord_tab,
            "lead_tab": notation.lead_tab,
            "chord_staff_png": _encode_png(notation.chord_staff_png),
            "lead_staff_png": _encode_png(notation.lead_staff_png),
            "lilypond_available": notation.lilypond_available,
            "midi_path": transcription.midi_path,
        }

        job.result = result
        job.status = JobStatus.DONE

        await emit("done", "Analysis complete!", 100)
        done_event = json.dumps({"stage": "done", "message": "Analysis complete!", "percent": 100})
        await job.progress_queue.put(done_event)

    except Exception as exc:
        import traceback
        error_msg = str(exc)
        logger.error(f"Job {job.job_id} failed: {error_msg}\n{traceback.format_exc()}")
        job.status = JobStatus.ERROR
        job.error = error_msg
        import json
        error_event = json.dumps({"stage": "error", "message": error_msg, "percent": 0})
        await job.progress_queue.put(error_event)


def _download(url: str, work_dir: str):
    from analyzer.downloader import download_audio
    return download_audio(url, os.path.join(work_dir, "download"))


def _separate(wav_path: str, work_dir: str):
    from analyzer.separator import separate_guitar
    return separate_guitar(wav_path, os.path.join(work_dir, "stems"))


def _transcribe(guitar_path: str, work_dir: str):
    from analyzer.transcriber import transcribe_audio
    return transcribe_audio(guitar_path, os.path.join(work_dir, "midi"))


def _detect_chords(transcription, guitar_path: str):
    from analyzer.chord_detector import detect_chords
    return detect_chords(
        transcription.chord_events,
        guitar_path,
        transcription.duration,
    )


def _generate_notation(chord_analysis, transcription, work_dir: str):
    from analyzer.notation import generate_notation
    return generate_notation(chord_analysis, transcription, os.path.join(work_dir, "notation"))


def _encode_png(png_path: Optional[str]) -> Optional[str]:
    """Base64-encode a PNG file for JSON transport."""
    if not png_path or not os.path.exists(png_path):
        return None
    with open(png_path, "rb") as f:
        return base64.b64encode(f.read()).decode()


# ---------------------------------------------------------------------------
# Dev entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
