#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${PROJECT_DIR}/.venv"

cd "${PROJECT_DIR}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required. Install Python 3.11+ and rerun setup.sh."
  exit 1
fi

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/python" -m pip install --upgrade pip wheel
"${VENV_DIR}/bin/python" -m pip install -r requirements.txt

mkdir -p backups logs

if [[ ! -f config.json ]]; then
  echo '{
  "caregiver_pin": "1234"
}' > config.json
  chmod 600 config.json
  echo "Created config.json with the default demo PIN. Change it before public use."
else
  echo "Found config.json."
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
  echo "Created .env from .env.example. Change CAREGIVER_PIN before public use."
else
  echo "Found .env."
fi

set -a
source .env
set +a

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8001}"

echo "Starting Alzheimer Assistant on http://${HOST}:${PORT}"
exec "${VENV_DIR}/bin/uvicorn" app:app --host "${HOST}" --port "${PORT}"
