#!/usr/bin/env bash
# start.sh - Start both backend and frontend dev servers

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🎸 Guitar Analyzer - Starting servers..."
echo ""

# Check Python venv (must be created with python3.11; numpy/demucs don't support 3.13)
VENV="$SCRIPT_DIR/backend/.venv"
if [ ! -d "$VENV" ]; then
  echo "📦 Creating Python virtual environment (python3.11)..."
  if command -v python3.11 &> /dev/null; then
    python3.11 -m venv "$VENV"
  else
    echo "❌  python3.11 not found. Please run:  brew install python@3.11"
    echo "   Then re-run:  bash setup.sh"
    exit 1
  fi
  echo "📥 Installing Python dependencies..."
  "$VENV/bin/pip" install -r "$SCRIPT_DIR/backend/requirements.txt"
fi

# Start backend
echo "🚀 Starting FastAPI backend on http://localhost:8000 ..."
cd "$SCRIPT_DIR/backend"
"$VENV/bin/python" -m uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Wait for backend to be ready
sleep 3

# Start frontend
echo "🌐 Starting React frontend on http://localhost:5173 ..."
cd "$SCRIPT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

echo ""
echo "✅ Both servers running!"
echo "   Frontend: http://localhost:5173"
echo "   Backend:  http://localhost:8000"
echo "   API docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

# Wait for Ctrl+C
trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM
wait
