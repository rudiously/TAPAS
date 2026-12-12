#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if ! command -v npm >/dev/null || [[ ! -x frontend/node_modules/.bin/vite ]]; then
  echo 'Install Node and run npm --prefix frontend ci --legacy-peer-deps from a network-enabled terminal.' >&2
  exit 1
fi
exec npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort "$@"
