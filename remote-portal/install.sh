#!/bin/bash
# Installs or updates the portal on the VPS. Safe to run again.
# It uses a new tunnel (wg1) and leaves the existing wg0 tunnel alone.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "Run this as root."; exit 1; }
ENDPOINT="${1:-129.121.188.41}"

if ip -4 route | grep -v 'dev wg1' | grep -qE '^10\.(50|60)\.'; then
  echo "ERROR: this server already uses 10.50.x.x or 10.60.x.x addresses."; exit 1
fi

echo "Installing packages..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -yq wireguard iptables conntrack iputils-ping tzdata python3 python3-flask python3-waitress openssh-client python3-asyncua </dev/null

umask 077
[ -s /etc/wireguard/wg1.key ] || wg genkey > /etc/wireguard/wg1.key
[ -s /etc/wireguard/mgmt ] || ssh-keygen -q -t ed25519 -N "" -C remote-portal-mgmt -f /etc/wireguard/mgmt
cat > /etc/wireguard/wg1.conf <<EOF
[Interface]
Address = 10.50.0.1/16
ListenPort = 51821
PrivateKey = $(cat /etc/wireguard/wg1.key)
PostUp = ip route replace 10.60.0.0/16 dev %i
EOF
printf 'net.ipv4.ip_forward=1\nnet.ipv4.ip_nonlocal_bind=1\n' > /etc/sysctl.d/99-remote-portal.conf
sysctl -q -p /etc/sysctl.d/99-remote-portal.conf

if command -v ufw >/dev/null; then
  ufw allow 51821/udp >/dev/null
  ufw allow in on wg0 to any port 8080 proto tcp >/dev/null
fi

mkdir -p /opt/remote-portal /var/lib/remote-portal
cp app.py pages.py generators.py logo.ico logo.png /opt/remote-portal/
cat > /etc/systemd/system/remote-portal.service <<EOF
[Unit]
Description=Remote site portal
After=network-online.target wg-quick@wg1.service
Wants=network-online.target wg-quick@wg1.service

[Service]
Environment=TZ=Asia/Kolkata PORTAL_ENDPOINT=$ENDPOINT
EnvironmentFile=-/etc/remote-portal.env
ExecStart=/usr/bin/python3 /opt/remote-portal/app.py
UMask=0077
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

if [ ! -f /var/lib/remote-portal/portal.db ]; then
  while true; do
    read -rsp "Choose an admin password (10+ characters, nothing shows as you type): " P1; echo
    read -rsp "Type it again: " P2; echo
    [ "$P1" = "$P2" ] || { echo "They don't match."; continue; }
    [ "${#P1}" -ge 10 ] || { echo "Too short."; continue; }
    break
  done
  printf '%s\n' "$P1" | python3 /opt/remote-portal/app.py set-password
fi

systemctl daemon-reload
systemctl enable -q wg-quick@wg1 remote-portal
systemctl is-active -q wg-quick@wg1 || systemctl start wg-quick@wg1
systemctl restart remote-portal
sleep 8
if systemctl is-active -q remote-portal && wg show wg1 >/dev/null; then
  journalctl -u remote-portal --since "-8s" --no-pager | grep -i error || echo "No errors found."
  echo "DONE. Open http://10.10.10.254:8080 on a PC with the current WireGuard tunnel active."
else
  echo "The portal did not start. Send this output:"; journalctl -u remote-portal -n 30 --no-pager; exit 1
fi
