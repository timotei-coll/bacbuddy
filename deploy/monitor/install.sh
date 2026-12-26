#!/bin/bash
# Installs the site's smoke detector (app/monitor.py): a check every 5 minutes, alerts by e-mail.
# Run as root by deploy.ps1; safe to run again. The alert address lives in /etc/bacbuddy-monitor.env
# (ALERT_EMAIL=...), outside the public repo; without it the alerts go to REVIEW_EMAIL.
set -e
APP=/opt/bacbuddy
mkdir -p /var/lib/bacbuddy-monitor && chown bacbuddy:bacbuddy /var/lib/bacbuddy-monitor
touch /etc/bacbuddy-monitor.env && chmod 600 /etc/bacbuddy-monitor.env
cat > /etc/systemd/system/bacbuddy-monitor.service <<UNIT
[Unit]
Description=BacBuddy: check the site and e-mail alerts
[Service]
Type=oneshot
User=bacbuddy
SupplementaryGroups=systemd-journal
WorkingDirectory=$APP
EnvironmentFile=-/etc/bacbuddy-monitor.env
ExecStart=$APP/.venv/bin/python -m app.monitor
TimeoutStartSec=120
UNIT
cat > /etc/systemd/system/bacbuddy-monitor.timer <<UNIT
[Unit]
Description=BacBuddy: check the site every 5 minutes
[Timer]
OnBootSec=3min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now bacbuddy-monitor.timer >/dev/null
echo "monitor: $(systemctl is-active bacbuddy-monitor.timer)"
