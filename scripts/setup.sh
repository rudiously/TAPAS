#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY="${PYTHON_BIN:-python3}"
if ! command -v "$PY" >/dev/null || ! command -v npm >/dev/null; then
  echo 'Activate a Python environment and install Node/npm before running setup.' >&2
  exit 1
fi
if ! "$PY" -c 'import uvicorn, api.main, xgboost, sklearn, pyarrow, shap, joblib' >/dev/null 2>&1; then
  "$PY" -m pip install -r requirements.txt
fi
if [[ ! -x frontend/node_modules/.bin/vite ]]; then
  # With the checked-in lockfile, optional WASM peers require legacy peer resolution.
  # Avoid removing any existing dependency directory.
  if [[ -d frontend/node_modules ]]; then
    echo 'Existing frontend/node_modules is incomplete. Review it before repairing dependencies in a network-enabled terminal.' >&2
    exit 1
  fi
  npm --prefix frontend ci --legacy-peer-deps
fi
npm --prefix frontend run build
