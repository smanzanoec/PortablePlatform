#!/bin/bash
# Start the backend (FastAPI) and the frontend dev server together.
# Settings are read from .env if present (see .env.example).
set -euo pipefail
cd "$(dirname "$0")"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

# The API has no authentication: keep it on localhost. The dashboard reaches
# it through the Vite proxy. Set BBOT_FRONTEND_HOST=0.0.0.0 to open the
# dashboard to other machines on a trusted network.
API_PORT=${BBOT_API_PORT:-8000}
FRONTEND_HOST=${BBOT_FRONTEND_HOST:-127.0.0.1}
export BBOT_API_TARGET="http://127.0.0.1:${API_PORT}"

cleanup() {
  echo -e "\n${BLUE}Shutting down services...${NC}"
  kill $(jobs -p) 2>/dev/null || true
  exit
}
trap cleanup SIGINT SIGTERM

echo -e "${BLUE}Starting BaristaBot Station...${NC}"

PYTHON_BIN=${BBOT_PYTHON:-}
if [ -z "$PYTHON_BIN" ]; then
  if [ -x ../.venv/bin/python ]; then
    PYTHON_BIN=../.venv/bin/python
  else
    PYTHON_BIN=python3
  fi
fi
export BBOT_PYTHON="$PYTHON_BIN"

echo -e "${GREEN}Starting backend (FastAPI) on 127.0.0.1:${API_PORT}...${NC}"
"$PYTHON_BIN" -m uvicorn backend.main:app --host 127.0.0.1 --port "$API_PORT" &

sleep 2

echo -e "${GREEN}Starting frontend (Vite) on ${FRONTEND_HOST}:5173...${NC}"
npm run dev -- --host "$FRONTEND_HOST" &

echo -e "${BLUE}Services are running!${NC}"
echo "Dashboard: http://${FRONTEND_HOST}:5173"
echo "Press Ctrl+C to stop all services."
wait
