#!/usr/bin/env bash
# Hybrid dev: Docker Qdrant + local API + local frontend
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "Missing .env — copy .env.example to .env and fill in API keys."
  exit 1
fi

echo "Starting Qdrant (Docker)..."
docker compose up -d qdrant

echo ""
echo "Start in separate terminals:"
echo "  cd backend && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
echo "  cd frontend && npm run dev"
echo ""
echo "  Qdrant:   http://localhost:6333"
echo "  Frontend: http://localhost:5173"
