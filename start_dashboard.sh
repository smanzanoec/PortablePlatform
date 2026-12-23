#!/usr/bin/env bash
# Launch the BaristaBot dashboard backend and frontend.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$ROOT/.venv/bin/python"

if [ ! -x "$PYTHON" ]; then
  echo "Virtualenv not found. Run $ROOT/install.sh first." >&2
  exit 1
fi

if [ ! -d "$ROOT/Dashboard/node_modules" ]; then
  echo "Frontend packages not found. Run $ROOT/install.sh first." >&2
  exit 1
fi

export BBOT_PYTHON="$PYTHON"
if [ -f "$ROOT/Dashboard/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT/Dashboard/.env"
  set +a
fi

exec "$ROOT/Dashboard/start_app.sh"
