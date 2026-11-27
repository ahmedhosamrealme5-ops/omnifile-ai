#!/bin/bash
# Start OmniFile AI locally (backend serves the built frontend on :8899)
set -e
cd "$(dirname "$0")/backend"
export TESSDATA_PREFIX="${TESSDATA_PREFIX:-/home/sandbox/tessdata}"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8899}"
