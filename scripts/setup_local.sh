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
  rand() { .venv/bin/python -c "import secrets; print(secrets.token_urlsafe($1))"; }
  SECRET="$(rand 64)"
  ADMIN_PW="$(rand 12)"
  MEO_PW="$(rand 12)"
  HM_PW="$(rand 12)"
  STUDENT_PW="$(rand 12)"
  ALUMNI_PW="$(rand 12)"
  sed -e "s|^SECRET_KEY=.*|SECRET_KEY=${SECRET}|" \
      -e "s|^SEED_ADMIN_PASSWORD=.*|SEED_ADMIN_PASSWORD=${ADMIN_PW}|" \
      -e "s|^SEED_MEO_PASSWORD=.*|SEED_MEO_PASSWORD=${MEO_PW}|" \
      -e "s|^SEED_HEADMASTER_PASSWORD=.*|SEED_HEADMASTER_PASSWORD=${HM_PW}|" \
      -e "s|^SEED_STUDENT_PASSWORD=.*|SEED_STUDENT_PASSWORD=${STUDENT_PW}|" \
      -e "s|^SEED_ALUMNI_PASSWORD=.*|SEED_ALUMNI_PASSWORD=${ALUMNI_PW}|" \
      ../.env.example > .env
  chmod 600 .env
  echo "Created backend/.env with a newly generated SECRET_KEY and random sample-user passwords (SEED_*_PASSWORD)"
fi

echo "==> Frontend"
cd "$ROOT/frontend"
npm install --no-audit --no-fund

echo
echo "Setup complete. Sample logins (from backend/.env, created on first start):"
echo "  Admin:       admin@schoolalumni.edu.in       password = SEED_ADMIN_PASSWORD"
echo "  MEO:         meo@district.edu.in             password = SEED_MEO_PASSWORD"
echo "  Headmaster:  headmaster@ghshyd.edu.in        password = SEED_HEADMASTER_PASSWORD"
echo "  Student:     student1@alumni.edu.in          password = SEED_STUDENT_PASSWORD"
echo "  Alumni:      alumni1@alumni.edu.in           password = SEED_ALUMNI_PASSWORD"
echo "  (run: grep '^SEED_' backend/.env to see the generated values)"
echo
echo "Start the app with:"
echo "  ./scripts/run_backend.sh     (terminal 1)"
echo "  ./scripts/run_frontend.sh    (terminal 2)"
echo "Then open http://localhost:5173"
