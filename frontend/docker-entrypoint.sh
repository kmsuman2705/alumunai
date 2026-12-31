#!/bin/sh
# Renders the nginx server block for the configured domain, then starts nginx.
# HTTPS is used only when SSL_ENABLED=true AND the certificate exists;
# otherwise plain HTTP is served (needed for the first certbot run).
set -eu

export DOMAIN="${DOMAIN:-_}"
CERT="/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"
TEMPLATE="/etc/nginx/templates/nginx-http.conf.template"
if [ "${SSL_ENABLED:-false}" = "true" ] && [ -f "$CERT" ]; then
  TEMPLATE="/etc/nginx/templates/nginx-https.conf.template"
fi

envsubst '${DOMAIN}' < "$TEMPLATE" > /etc/nginx/conf.d/portal.conf

# Reload nginx when certbot renews the certificate on the host volume.
(
  while :; do
    sleep 6h
    if [ -f "$CERT" ] && [ "${SSL_ENABLED:-false}" = "true" ]; then
      nginx -s reload || true
    fi
  done
) &

exec nginx -g 'daemon off;'
