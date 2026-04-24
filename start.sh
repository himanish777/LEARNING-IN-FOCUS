#!/usr/bin/env bash
# start.sh — Start RTRP backend + frontend (Git Bash / WSL)
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "═══════════════════════════════════════"
echo "  RTRP — Starting services"
echo "═══════════════════════════════════════"

# ── Backend ──────────────────────────────────────────────────────────────────
echo ""
echo "[1/2] Starting FastAPI backend on :8000 ..."
cd "$ROOT/backend"
export PYTHONPATH="$ROOT/backend"
./venv/Scripts/uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Give uvicorn a moment to bind
sleep 2

# ── Frontend ─────────────────────────────────────────────────────────────────
echo "[2/2] Starting React frontend on :5173 ..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "═══════════════════════════════════════"
echo "  Backend  →  http://localhost:8000"
echo "  API docs →  http://localhost:8000/docs"
echo "  Frontend →  http://localhost:5173"
echo "  Admin    →  http://localhost:5173/admin/login"
echo "═══════════════════════════════════════"
echo ""
echo "  Admin credentials: admin / password"
echo ""
echo "  Press Ctrl+C to stop both services."
echo "═══════════════════════════════════════"

# Shut down both on Ctrl+C
trap 'echo ""; echo "Stopping services..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0' INT TERM
wait
