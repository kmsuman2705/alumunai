#!/usr/bin/env bash
# Creates (or resets) the first administrator in production.
# Reads ADMIN_PASSWORD from .env, or prompts if it is empty.
set -euo pipefail
cd "$(dirname "$0")/.."

email="${1:?Usage: $0 admin@example.org}"
set -a; . ./.env; set +a

if [[ -n "${ADMIN_PASSWORD:-}" ]]; then
  docker compose exec -T -e ADMIN_PASSWORD="$ADMIN_PASSWORD" backend \
    python -m app.create_admin --email "$email"
else
  docker compose exec -it backend python -m app.create_admin --email "$email"
fi
