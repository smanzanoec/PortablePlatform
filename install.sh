#!/usr/bin/env bash
# Install the BaristaBot platform libraries, dashboard backend, and frontend.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

need uv
need node
need npm

NODE_MAJOR="$(node -p "process.versions.node.split('.')[0]")"
if [ "$NODE_MAJOR" -lt 20 ]; then
  echo "Node.js 20+ is required (found $(node --version))." >&2
  exit 1
fi

WHEEL_DIR="$ROOT/Software/wheels"
if [ ! -d "$WHEEL_DIR" ]; then
  echo "Wheel directory not found: $WHEEL_DIR" >&2
  exit 1
fi

echo "Creating Python 3.12 virtualenv in $ROOT/.venv"
uv venv --python 3.12 "$ROOT/.venv"
PYTHON="$ROOT/.venv/bin/python"

echo "Installing platform wheels and their public dependencies"
uv pip install --python "$PYTHON" \
  --find-links "$WHEEL_DIR" \
  "numpy<2" \
  "pymodbus>=2.5.3,<3" \
  "python-engineio>=3.13,<4" \
  "setuptools<81" \
  commanduino \
  commanduinolabware \
  SerialLabware \
  ChemputerAPI \
  chempiler \
  xdl \
  ccad \
  AnalyticalLabware \
  baristabotxdl

echo "Installing dashboard backend requirements"
uv pip install --python "$PYTHON" -r "$ROOT/Dashboard/backend/requirements.txt"

echo "Installing profile analysis requirements"
uv pip install --python "$PYTHON" \
  matplotlib \
  seaborn \
  openpyxl

echo "Installing dashboard frontend packages"
(cd "$ROOT/Dashboard" && npm install)

if [ ! -f "$ROOT/Dashboard/.env" ]; then
  cat > "$ROOT/Dashboard/.env" <<EOF
BBOT_DATA_DIR=$ROOT/Experiments
BBOT_PYTHON=$PYTHON
BBOT_GENERATED_DIR=$ROOT/Dashboard/generated_recipes
BBOT_XDL_OUTPUT_DIR=$ROOT/Dashboard/logs
EOF
  echo "Wrote $ROOT/Dashboard/.env"
fi

echo
echo "Install complete."
echo "Start the dashboard with: $ROOT/start_dashboard.sh"
echo "Then open http://127.0.0.1:5173"
