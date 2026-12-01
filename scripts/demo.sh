#!/usr/bin/env bash
# The 5-minute SANGAMA story. SYNTHETIC DATA. Creates no database: the demo server keeps
# everything in memory and forgets it when it stops.
#
#   bash scripts/demo.sh            # starts its own demo server on :8000, runs the story, stops it
#   SANGAMA_URL=http://host:8000 bash scripts/demo.sh   # against an already running demo server
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; elif [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi
fi
export PYTHONIOENCODING=utf-8
if [ -z "${SANGAMA_URL:-}" ]; then
  "$PY" scripts/dev_server.py --port 8000 >/dev/null 2>&1 &
  SERVER=$!
  trap 'kill $SERVER 2>/dev/null || true' EXIT
  for _ in $(seq 1 60); do curl -sf http://127.0.0.1:8000/healthz >/dev/null && break; sleep 1; done
fi
"$PY" scripts/demo.py
