#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
[ -f .env ] || { echo "Run ./scripts/setup_local.sh first"; exit 1; }
# Bound to loopback only (never 0.0.0.0)
exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
