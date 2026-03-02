#!/usr/bin/env bash
# setup.sh - One-time setup: create venv and install all dependencies.
# Run this once before using start.sh.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🎸 Guitar Analyzer Setup"
echo "========================"

# Prefer python3.11 — required because numpy/demucs/basic-pitch don't yet
# support Python 3.12+. Python 3.11 is available via `brew install python@3.11`.
if command -v python3.11 &> /dev/null; then
  PYTHON=$(command -v python3.11)
elif command -v python3.10 &> /dev/null; then
  PYTHON=$(command -v python3.10)
else
  echo "❌  Python 3.11 not found."
  echo "   The audio AI libraries (demucs, basic-pitch, numpy 1.x) only support"
  echo "   Python 3.10 or 3.11. Please install it first:"
  echo ""
  echo "      brew install python@3.11"
  echo ""
  exit 1
fi

PY_VERSION=$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✓ Using Python $PY_VERSION  ($PYTHON)"

# Check for ffmpeg
if ! command -v ffmpeg &> /dev/null; then
  echo "⚠  ffmpeg not found. Install with: brew install ffmpeg"
  echo "   ffmpeg is required for audio conversion."
fi

# Check for LilyPond (optional)
if command -v lilypond &> /dev/null; then
  echo "✓ LilyPond found — staff notation PNG will be generated"
else
  echo "ℹ  LilyPond not found. Staff notation PNG will be skipped."
  echo "   Install with: brew install lilypond"
fi

# Create venv
VENV="$SCRIPT_DIR/backend/.venv"
if [ ! -d "$VENV" ]; then
  echo ""
  echo "📦 Creating Python virtual environment..."
  "$PYTHON" -m venv "$VENV"
fi

# Install Python deps
echo "📥 Installing Python dependencies (this may take a few minutes)..."
"$VENV/bin/pip" install --upgrade pip -q
"$VENV/bin/pip" install -r "$SCRIPT_DIR/backend/requirements.txt"
echo "✓ Python dependencies installed"

# Install Node deps
echo ""
echo "📥 Installing Node.js dependencies..."
cd "$SCRIPT_DIR/frontend"
npm install --silent
echo "✓ Node.js dependencies installed"

echo ""
echo "✅ Setup complete!"
echo ""
echo "   Next steps:"
echo "   1. Run:  bash start.sh"
echo "   2. Open: http://localhost:5173"
echo ""
echo "   ⚠  Note: First analysis will download Demucs model (~1.5GB)"
