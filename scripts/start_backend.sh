#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY="${PYTHON_BIN:-python3}"
if ! command -v "$PY" >/dev/null || ! "$PY" -c 'import uvicorn, api.main' >/dev/null; then
  echo 'Activate the TAPAS Python environment or set PYTHON_BIN, then run scripts/setup.sh.' >&2
  exit 1
fi
exec "$PY" -m uvicorn api.main:app --host 127.0.0.1 --port 8000 "$@"
