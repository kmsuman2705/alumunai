#!/usr/bin/env bash
# Obtain the first Let's Encrypt certificate, then switch nginx to HTTPS.
# Prerequisites: DOMAIN in .env points to this Lightsail instance's public IP,
# ports 80 and 443 are open in the Lightsail firewall, and SSL_ENABLED=false.
set -euo pipefail
cd "$(dirname "$0")/.."

set -a; . ./.env; set +a
: "${DOMAIN:?set DOMAIN in .env}"
: "${ADMIN_EMAIL:?set ADMIN_EMAIL in .env}"

mkdir -p certbot/conf certbot/www
docker compose up -d
sleep 3

if [ -f "certbot/conf/live/${DOMAIN}/fullchain.pem" ]; then
  echo "Certificate already exists for ${DOMAIN}; skipping certbot."
else
  docker compose run --rm --entrypoint certbot certbot certonly \
    --webroot --webroot-path=/var/www/certbot \
    --email "$ADMIN_EMAIL" --agree-tos --no-eff-email \
    -d "$DOMAIN"
fi

# Enable the HTTPS nginx config
sed -i 's/^SSL_ENABLED=.*/SSL_ENABLED=true/' .env
docker compose up -d --force-recreate web
echo "HTTPS enabled for https://$DOMAIN"
