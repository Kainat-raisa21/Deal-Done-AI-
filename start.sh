#!/usr/bin/env bash
# Deal Done AI — local dev launcher
# Usage: ./start.sh

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "  🎯  Deal Done AI — starting..."
echo ""

# ── Check .env ────────────────────────────────────────────────────────────
if [ ! -f "$ROOT/.env" ]; then
  echo "  ⚠️  .env not found. Copy .env.example and fill in your keys:"
  echo "      cp .env.example .env"
  exit 1
fi

# ── Install Python deps ───────────────────────────────────────────────────
if ! python -c "import fastapi" 2>/dev/null; then
  echo "  📦  Installing Python dependencies..."
  pip install -r "$ROOT/requirements.txt" --break-system-packages -q
fi

# ── Install and build frontend ────────────────────────────────────────────
if [ ! -d "$ROOT/frontend/dist" ]; then
  echo "  📦  Installing frontend dependencies..."
  cd "$ROOT/frontend" && npm install -q
  echo "  🔨  Building frontend..."
  npm run build
  cd "$ROOT"
fi

# ── Start FastAPI ─────────────────────────────────────────────────────────
echo "  ✅  Starting server on http://localhost:8000"
echo "  ⚡  Ctrl+C to stop"
echo ""
cd "$ROOT"
uvicorn backend.api:app --host 0.0.0.0 --port 8000 --reload
