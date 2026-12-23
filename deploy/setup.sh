#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 server for BacBuddy (any provider).
# Run as root ON THE SERVER:   bash setup.sh [domain]
#   domain  optional, e.g. bacbuddy.ro (its DNS A record must point to this server).
#           Without it, a free <ip>.sslip.io address is used.
#
# It installs packages, creates the "bacbuddy" system user, the systemd service and
# HTTPS with Caddy. The code itself is sent from your PC with deploy/deploy.ps1
# (or cloned from GitHub when the repo is public).
set -euo pipefail

APP_DIR="/opt/bacbuddy"
DOMAIN="${1:-}"

echo "==> System packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y -q
apt-get install -y -q python3-venv python3-pip git caddy ufw fail2ban unattended-upgrades

echo "==> Firewall (SSH, HTTP, HTTPS only)"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo "==> Automatic security updates + fail2ban for SSH"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
cat > /etc/fail2ban/jail.local <<'EOF'
[sshd]
enabled = true
maxretry = 5
bantime = 1h
EOF
systemctl enable --now fail2ban unattended-upgrades

echo "==> App user and folder"
id bacbuddy >/dev/null 2>&1 || useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin bacbuddy
mkdir -p "$APP_DIR"
chown bacbuddy:bacbuddy "$APP_DIR"

echo "==> Background service"
cat > /etc/systemd/system/bacbuddy.service <<UNIT
[Unit]
Description=BacBuddy web app
After=network.target

[Service]
User=bacbuddy
Group=bacbuddy
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/.venv/bin/uvicorn app.server:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable bacbuddy

echo "==> HTTPS with Caddy (free Let's Encrypt certificate)"
if [ -z "$DOMAIN" ]; then
  IP=$(curl -4 -s https://ifconfig.me || hostname -I | awk '{print $1}')
  DOMAIN="${IP//./-}.sslip.io"
fi
cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
    encode gzip
    reverse_proxy 127.0.0.1:8000
}
CADDY
systemctl restart caddy

echo ""
echo "Server ready. Address: https://$DOMAIN"
echo "Next, from your PC:  powershell -File deploy\\deploy.ps1 -Server root@<server-ip>"
echo "Then put your key in $APP_DIR/.env (see .env.example) and: systemctl restart bacbuddy"
