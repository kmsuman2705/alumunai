#!/usr/bin/env bash
# One-time local setup: Python venv, backend dependencies, .env with a fresh random secret, frontend packages.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then PY="$c"; break; fi
done
[ -n "$PY" ] || { echo "Python 3.11 or newer is required"; exit 1; }
command -v npm >/dev/null || { echo "Node.js 20+ (with npm) is required"; exit 1; }

echo "==> Backend"
cd "$ROOT/backend"
"$PY" -m venv .venv
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements-dev.txt

if [ ! -f .env ]; then
  SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(64))')"
  sed "s|^SECRET_KEY=.*|SECRET_KEY=${SECRET}|" .env.example > .env
  chmod 600 .env
  echo "Created backend/.env with a newly generated SECRET_KEY"
fi

echo "==> Frontend"
cd "$ROOT/frontend"
npm install --no-audit --no-fund

echo
echo "Setup complete. Start the app with:"
echo "  ./scripts/run_backend.sh     (terminal 1)"
echo "  ./scripts/run_frontend.sh    (terminal 2)"
echo "Then open http://localhost:5173"
