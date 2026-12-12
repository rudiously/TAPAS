#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY="${PYTHON_BIN:-python3}"
"$PY" -m unittest discover -s tests -p 'test_tapas*.py'
node --test frontend/tests/planningContext.test.mjs
npm --prefix frontend run build
if ! curl -fsS --max-time 3 "${TAPAS_BACKEND_URL:-http://127.0.0.1:8000}/health"; then
  echo 'The API is not reachable. Start scripts/start_backend.sh in a separate terminal and retry the health check.' >&2
  exit 1
fi
printf '\n'
