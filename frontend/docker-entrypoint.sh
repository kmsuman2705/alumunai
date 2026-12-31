#!/bin/sh
# Renders the nginx server block for the configured domain, then starts nginx.
# SSL_ENABLED=false serves plain HTTP (needed for the first certbot run).
set -eu

export DOMAIN="${DOMAIN:-_}"
TEMPLATE="/etc/nginx/templates/nginx-https.conf.template"
if [ "${SSL_ENABLED:-true}" = "false" ]; then
  TEMPLATE="/etc/nginx/templates/nginx-http.conf.template"
fi

envsubst '${DOMAIN}' < "$TEMPLATE" > /etc/nginx/conf.d/portal.conf

# Reload nginx when certbot renews the certificate on the host volume.
(
  while :; do
    sleep 6h
    if [ -f "/etc/letsencrypt/live/${DOMAIN}/fullchain.pem" ]; then
      nginx -s reload || true
    fi
  done
) &

exec nginx -g 'daemon off;'
