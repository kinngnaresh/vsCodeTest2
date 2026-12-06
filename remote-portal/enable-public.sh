#!/bin/bash
# Puts the admin portal on the internet with HTTPS and phone-code login.
# Usage: bash enable-public.sh [your.domain.com]     Safe to run again.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run this as root."; exit 1; }
DOMAIN="${1:-129-121-188-41.sslip.io}"
[[ "$DOMAIN" =~ ^[a-z0-9.-]+$ ]] || { echo "Use a lowercase domain name, without https://"; exit 1; }
APP=/opt/remote-portal/app.py

echo "Installing the web server..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null
apt-get install -yq caddy qrencode curl </dev/null >/dev/null

# Phone-code login comes first: the portal refuses public visitors without it.
python3 $APP has-2fa || python3 $APP setup-2fa

echo "PORTAL_DOMAIN=$DOMAIN" > /etc/remote-portal.env
[ -f /etc/caddy/Caddyfile.original ] || cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.original
cat > /etc/caddy/Caddyfile <<EOF
$DOMAIN {
	header Strict-Transport-Security "max-age=31536000"
	reverse_proxy 127.0.0.1:8080 {
		header_up X-Real-IP {remote_host}
	}
}
EOF
chmod 644 /etc/caddy/Caddyfile
if command -v ufw >/dev/null; then ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; fi
systemctl restart remote-portal
systemctl enable -q caddy
systemctl restart caddy

echo "Getting the HTTPS certificate (up to 2 minutes)..."
for _ in $(seq 24); do
  if curl -fsS -o /dev/null "https://$DOMAIN/login" 2>/dev/null; then
    echo "DONE. Open https://$DOMAIN from anywhere."
    exit 0
  fi
  sleep 5
done
echo "The secure page is not ready. Send this output:"
journalctl -u caddy -n 15 --no-pager | cut -c1-400
exit 1
