#!/usr/bin/env bash
# Build and start the Lightsail stack (or update an existing deployment).
# Usage: ./scripts/deploy.sh [build|up|down|restart|logs|status]
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -f .env ]]; then
  echo ".env not found. Run: cp .env.deploy.example .env  (then edit DOMAIN and SECRET_KEY)" >&2
  exit 1
fi

set -a; . ./.env; set +a
if [[ -z "${DOMAIN:-}" || "$DOMAIN" == "portal.example.org" ]]; then
  echo "Set DOMAIN in .env to your Lightsail domain/IP before deploying." >&2
  exit 1
fi
if [[ -z "${SECRET_KEY:-}" || "$SECRET_KEY" == "replace-me-with-a-long-random-secret" || "${#SECRET_KEY}" -lt 32 ]]; then
  echo "Set SECRET_KEY in .env (>= 32 random chars). Generate: python3 -c \"import secrets; print(secrets.token_urlsafe(64))\"" >&2
  exit 1
fi

cmd="${1:-up}"
case "$cmd" in
  build)   docker compose build --pull ;;
  up)      docker compose build && docker compose up -d ;;
  down)    docker compose down ;;
  restart) docker compose restart ;;
  logs)    docker compose logs -f --tail=200 ;;
  status)  docker compose ps ;;
  *)
    echo "Usage: $0 [build|up|down|restart|logs|status]" >&2
    exit 1
    ;;
esac
