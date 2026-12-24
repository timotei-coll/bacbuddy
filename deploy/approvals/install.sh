#!/bin/bash
# Installs the watcher that publishes approved packages of new exam material (see apply.sh).
# Run as root by deploy.ps1; safe to run again.
set -e
APP=/opt/bacbuddy
mkdir -p "$APP/staging"
chown bacbuddy:bacbuddy "$APP/staging"
chmod 750 "$APP/staging"
cat > /etc/systemd/system/bacbuddy-review.service <<EOF
[Unit]
Description=BacBuddy: install approved packages of new exam material
[Service]
Type=oneshot
ExecStart=/bin/bash $APP/deploy/approvals/apply.sh
EOF
cat > /etc/systemd/system/bacbuddy-review.path <<EOF
[Unit]
Description=BacBuddy: watch for approved packages
[Path]
PathChanged=$APP/staging
MakeDirectory=yes
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/bacbuddy-review.timer <<EOF
[Unit]
Description=BacBuddy: check approved packages every 5 minutes (backup for the path watcher)
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now bacbuddy-review.path bacbuddy-review.timer >/dev/null
echo "review watcher: $(systemctl is-active bacbuddy-review.path)"
