#!/usr/bin/env bash
# Deal Done AI — hot-reload dev mode (backend + frontend in parallel)
# Usage: ./dev.sh

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "  🎯  Deal Done AI — dev mode"
echo "  Backend  → http://localhost:8000"
echo "  Frontend → http://localhost:5173"
echo ""

# Kill both on Ctrl+C
trap 'echo ""; echo "  Shutting down..."; kill $(jobs -p) 2>/dev/null' EXIT

# Backend
cd "$ROOT"
uvicorn backend.api:app --host 0.0.0.0 --port 8000 --reload &

# Frontend
cd "$ROOT/frontend"
npm run dev &

wait
