#!/usr/bin/env bash
# One-shot Lightsail setup: generates .env (with random secrets), configures DNS
# for the chosen domain, builds and starts the Docker Compose stack, obtains HTTPS,
# and creates the first administrator.
#
# Usage:
#   ./scripts/setup_lightsail.sh [domain]        # default: schoolalumuni.suwebsolutions.com
#   DOMAIN=portal.example.org ./scripts/setup_lightsail.sh
#
# Examples:
#   ./scripts/setup_lightsail.sh
#   ./scripts/setup_lightsail.sh portal.yourdomain.com
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -n "${1:-}" ]]; then
  DOMAIN="$1"
else
  DOMAIN="${DOMAIN:-schoolalumuni.suwebsolutions.com}"
fi
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@${DOMAIN}}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-}"
# Route 53 hosted zone to update automatically (optional).
ROUTE53_ZONE_ID="${ROUTE53_ZONE_ID:-}"

echo "==> Setting up Student Alumni Portal"
echo "    Domain:  ${DOMAIN}"
echo "    Contact: ${ADMIN_EMAIL}"

# --- 1. Prerequisites -------------------------------------------------------
command -v docker >/dev/null || { echo "Docker is not installed. See docs/DEPLOY_LIGHTSAIL.md §1." >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "docker compose plugin is required." >&2; exit 1; }

# --- 2. Generate .env with strong random secrets ----------------------------
if [[ -f .env ]]; then
  echo "==> .env already exists; updating DOMAIN/URLs and keeping existing secrets"
  # shellcheck disable=SC1091
  set -a; . ./.env; set +a
  SECRET_KEY="${SECRET_KEY:-}"
  ADMIN_PASSWORD="${ADMIN_PASSWORD:-}"
else
  echo "==> Creating .env from .env.deploy.example"
  cp .env.deploy.example .env
  SECRET_KEY=""
  ADMIN_PASSWORD=""
fi

if [[ -z "${SECRET_KEY}" || "${#SECRET_KEY}" -lt 32 || "${SECRET_KEY}" == replace-me* ]]; then
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))' 2>/dev/null || \
                openssl rand -base64 48 | tr -d '\n+/=')"
fi
if [[ -z "${ADMIN_PASSWORD}" ]]; then
  # 8+ chars with letters and digits, as required by app.create_admin
  ADMIN_PASSWORD="$(python3 -c 'import secrets,string; a=string.ascii_letters+string.digits; print("".join(secrets.choice(a) for _ in range(16)))' 2>/dev/null || \
                    openssl rand -base64 12 | tr -d '\n+/=')Admin1"
fi

set_env() {
  # key value -> replace or append a KEY=value line in .env (no sed escaping pitfalls)
  local key="$1" value="$2" tmp
  tmp="$(mktemp)"
  grep -v "^${key}=" .env > "$tmp" || true
  printf '%s=%s\n' "$key" "$value" >> "$tmp"
  mv "$tmp" .env
  chmod 600 .env
}

set_env DOMAIN          "${DOMAIN}"
set_env SECRET_KEY      "${SECRET_KEY}"
set_env FRONTEND_URL    "https://${DOMAIN}"
set_env CORS_ORIGINS    "https://${DOMAIN}"
set_env ADMIN_EMAIL     "${ADMIN_EMAIL}"
set_env ADMIN_PASSWORD  "${ADMIN_PASSWORD}"
set_env SMTP_FROM       "noreply@${DOMAIN}"
set_env ENVIRONMENT     "production"
set_env SEED_SAMPLE_DATA "true"
set_env ALLOW_DEMO_DATA  "true"
set_env SSL_ENABLED     "false"

# Passwords for the seeded sample users (demo school, staff, news, events, images).
gen_pw() {
  python3 -c 'import secrets,string; a=string.ascii_letters+string.digits; print("".join(secrets.choice(a) for _ in range(16)))' 2>/dev/null || \
    openssl rand -base64 12 | tr -d '\n+/='
}
for key in SEED_ADMIN_PASSWORD SEED_MEO_PASSWORD SEED_HEADMASTER_PASSWORD SEED_STUDENT_PASSWORD SEED_ALUMNI_PASSWORD; do
  current="$(grep "^${key}=" .env | cut -d= -f2- || true)"
  if [[ -z "${current}" ]]; then
    set_env "$key" "$(gen_pw)"
  fi
done

# --- 3. Point the domain at this server's public IP -------------------------
if [[ -z "${PUBLIC_IP:-}" ]]; then
  PUBLIC_IP="$(curl -fsS https://api.ipify.org 2>/dev/null || curl -fsS https://checkip.amazonaws.com 2>/dev/null || true)"
fi

if [[ -n "${ROUTE53_ZONE_ID}" ]]; then
  command -v aws >/dev/null || { echo "aws CLI is required for ROUTE53_ZONE_ID." >&2; exit 1; }
  if [[ -z "${PUBLIC_IP}" ]]; then
    echo "Could not detect the public IP; set PUBLIC_IP=<ip> and rerun." >&2; exit 1
  fi
  echo "==> Creating/updating Route 53 A record ${DOMAIN} -> ${PUBLIC_IP}"
  aws route53 change-resource-record-sets --hosted-zone-id "${ROUTE53_ZONE_ID}" \
    --change-batch "{\"Changes\":[{\"Action\":\"UPSERT\",\"ResourceRecordSet\":{\"Name\":\"${DOMAIN}.\",\"Type\":\"A\",\"TTL\":300,\"ResourceRecords\":[{\"Value\":\"${PUBLIC_IP}\"}]}}]}" >/dev/null
else
  echo
  echo "==> DNS: create an A record for ${DOMAIN} pointing to this server's public IP:"
  if [[ -n "${PUBLIC_IP}" ]]; then
    echo "      ${DOMAIN}   A   ${PUBLIC_IP}"
  else
    echo "      ${DOMAIN}   A   <Lightsail static IP>"
  fi
  echo "    (If your DNS is hosted in Route 53, rerun with ROUTE53_ZONE_ID=Z... to do this automatically.)"
  echo
  read -r -p "Press Enter once DNS has propagated (or Ctrl+C to set it up first)... " _
fi

# --- 4. Build and start the stack ------------------------------------------
echo "==> Building and starting containers"
docker compose build
docker compose up -d

# Wait for DNS to resolve to this host before requesting a certificate
echo "==> Waiting for ${DOMAIN} to resolve"
for i in $(seq 1 24); do
  if getent hosts "${DOMAIN}" >/dev/null 2>&1; then
    break
  fi
  sleep 5
done
if ! getent hosts "${DOMAIN}" >/dev/null 2>&1; then
  echo "WARNING: ${DOMAIN} does not resolve yet. HTTP is running; run ./scripts/init_ssl.sh after DNS propagates." >&2
  exit 0
fi

# --- 5. HTTPS via Let's Encrypt --------------------------------------------
mkdir -p certbot/conf certbot/www
if [ -f "certbot/conf/live/${DOMAIN}/fullchain.pem" ]; then
  echo "==> Certificate already exists for ${DOMAIN}; skipping certbot"
else
  echo "==> Requesting Let's Encrypt certificate"
  docker compose run --rm --entrypoint certbot certbot certonly \
    --webroot --webroot-path=/var/www/certbot \
    --email "${ADMIN_EMAIL}" --agree-tos --no-eff-email \
    -d "${DOMAIN}"
fi

set_env SSL_ENABLED "true"
docker compose up -d --force-recreate web

# --- 6. First administrator ------------------------------------------------
echo "==> Creating administrator ${ADMIN_EMAIL}"
docker compose exec -T -e ADMIN_PASSWORD="${ADMIN_PASSWORD}" backend \
  python -m app.create_admin --email "${ADMIN_EMAIL}" --first-name Admin

echo
echo "================================================================"
echo "  Portal is live at:  https://${DOMAIN}"
echo "  Admin login:        ${ADMIN_EMAIL}"
echo "  Admin password:     ${ADMIN_PASSWORD}   (also saved in .env)"
echo "  Health check:       https://${DOMAIN}/api/health"
echo
echo "  Demo sample logins (seeded automatically with images/banners):"
echo "    admin@schoolalumni.edu.in      -> SEED_ADMIN_PASSWORD"
echo "    meo@district.edu.in            -> SEED_MEO_PASSWORD"
echo "    headmaster@ghshyd.edu.in       -> SEED_HEADMASTER_PASSWORD"
echo "    student1@alumni.edu.in         -> SEED_STUDENT_PASSWORD"
echo "    alumni1@alumni.edu.in          -> SEED_ALUMNI_PASSWORD"
echo "    (passwords are in .env: grep '^SEED_' .env)"
echo "================================================================"
echo "  Stop:   ./scripts/deploy.sh down"
echo "  Start:  ./scripts/deploy.sh up"
echo "  Logs:   ./scripts/deploy.sh logs"
echo "================================================================"
