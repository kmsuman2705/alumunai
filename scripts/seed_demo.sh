#!/usr/bin/env bash
# Enable (or refresh) the demo school, users and bundled images on an existing Lightsail deployment.
# Idempotent: only missing rows / missing image files are created.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -f .env ]]; then
  echo ".env not found" >&2; exit 1
fi

set_env() {
  local key="$1" value="$2" tmp
  tmp="$(mktemp)"
  grep -v "^${key}=" .env > "$tmp" || true
  printf '%s=%s\n' "$key" "$value" >> "$tmp"
  mv "$tmp" .env
  chmod 600 .env
}

gen_pw() {
  python3 -c 'import secrets,string; a=string.ascii_letters+string.digits; print("".join(secrets.choice(a) for _ in range(16)))' 2>/dev/null || \
    openssl rand -base64 12 | tr -d '\n+/='
}

set_env SEED_SAMPLE_DATA "true"
set_env ALLOW_DEMO_DATA "true"
for key in SEED_ADMIN_PASSWORD SEED_MEO_PASSWORD SEED_HEADMASTER_PASSWORD SEED_STUDENT_PASSWORD SEED_ALUMNI_PASSWORD; do
  current="$(grep "^${key}=" .env | cut -d= -f2- || true)"
  if [[ -z "${current}" ]]; then set_env "$key" "$(gen_pw)"; fi
done

docker compose build backend
docker compose up -d --force-recreate backend
docker compose logs --tail=30 backend

echo
echo "Demo data enabled. Sample logins (passwords in .env):"
echo "  admin@schoolalumni.edu.in    SEED_ADMIN_PASSWORD"
echo "  meo@district.edu.in          SEED_MEO_PASSWORD"
echo "  headmaster@ghshyd.edu.in     SEED_HEADMASTER_PASSWORD"
echo "  student1@alumni.edu.in       SEED_STUDENT_PASSWORD"
echo "  alumni1@alumni.edu.in        SEED_ALUMNI_PASSWORD"
