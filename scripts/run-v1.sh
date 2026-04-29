#!/usr/bin/env bash
set -euo pipefail

# Start the V1 API and web app together for local development.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_HOST="${API_HOST:-127.0.0.1}"
API_PORT="${API_PORT:-8000}"
WEB_HOST="${WEB_HOST:-127.0.0.1}"
WEB_PORT="${WEB_PORT:-3000}"

cleanup() {
  if [[ -n "${API_PID:-}" ]]; then
    kill "${API_PID}" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

cd "${ROOT_DIR}"

if ! command -v pnpm >/dev/null 2>&1; then
  echo "pnpm is required but not installed."
  exit 1
fi

if ! python3 -c "import uvicorn" >/dev/null 2>&1; then
  echo "python3 with uvicorn is required but not available."
  exit 1
fi

echo "Starting API on http://${API_HOST}:${API_PORT}"
python3 -m uvicorn app.main:app \
  --reload \
  --app-dir apps/api \
  --host "${API_HOST}" \
  --port "${API_PORT}" &
API_PID=$!

echo "Starting web on http://${WEB_HOST}:${WEB_PORT}"
pnpm --filter web dev --hostname "${WEB_HOST}" --port "${WEB_PORT}"
