#!/usr/bin/env bash
set -euo pipefail

# Usage: BACKEND_PORT=8000 FRONTEND_PORT=5173 ./run_all.sh
BACKEND_PORT=${BACKEND_PORT:-8000}
FRONTEND_PORT=${FRONTEND_PORT:-5173}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BACKEND_PY="$ROOT/venv/bin/python"
if [[ ! -x "$BACKEND_PY" ]]; then
  BACKEND_PY="$(command -v python3 || true)"
fi
if [[ -z "$BACKEND_PY" ]]; then
  echo "python3 not found. create venv or install python." >&2
  exit 1
fi

cleanup() {
  [[ -n "${BACKEND_PID:-}" ]] && kill "$BACKEND_PID" 2>/dev/null || true
  [[ -n "${FRONTEND_PID:-}" ]] && kill "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd "$ROOT"
MAX_DIM=${VIDEO_MAX_DIM:-640}
echo "Ensuring videos are <= ${MAX_DIM}px..."
if ! PYTHONUNBUFFERED=1 "$BACKEND_PY" -m backend.scripts.downscale_videos --max-dim "$MAX_DIM"; then
  echo "[warn] video downscale step failed (continuing)." >&2
fi
echo "Preparing video metadata & detection cache..."
if ! PYTHONUNBUFFERED=1 "$BACKEND_PY" -m backend.scripts.prepare_videos; then
  echo "[warn] video preparation failed (continuing anyway)." >&2
fi

echo "Starting backend on http://localhost:${BACKEND_PORT} ..."
PYTHONUNBUFFERED=1 "$BACKEND_PY" -m uvicorn backend.main:app --host 0.0.0.0 --port "$BACKEND_PORT" &
BACKEND_PID=$!

cd "$ROOT/frontend"
export VITE_API_BASE="http://localhost:${BACKEND_PORT}"
export VITE_WS_BASE="ws://localhost:${BACKEND_PORT}"
export VITE_DEMO="false"
echo "Starting frontend on http://localhost:${FRONTEND_PORT} ..."
npm run dev -- --host --port "$FRONTEND_PORT" &
FRONTEND_PID=$!

echo "Backend PID: $BACKEND_PID"
echo "Frontend PID: $FRONTEND_PID"
echo "Press Ctrl+C to stop both. First exit stops the other process."

wait -n
