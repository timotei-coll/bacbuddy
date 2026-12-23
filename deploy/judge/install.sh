#!/bin/bash
# Installs the C++ judge on the server (run as root, from the app folder): g++, the worker and the
# systemd socket + locked service. Safe to run again.
set -e
cd "$(dirname "$0")"
command -v g++ >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -q g++
install -d -m 755 /usr/local/lib/bacbuddy-judge
install -m 644 worker.py /usr/local/lib/bacbuddy-judge/worker.py
install -m 644 bacbuddy-judge.socket /etc/systemd/system/bacbuddy-judge.socket
install -m 644 bacbuddy-judge@.service /etc/systemd/system/bacbuddy-judge@.service
systemctl daemon-reload
systemctl enable --now bacbuddy-judge.socket
systemctl restart bacbuddy-judge.socket
echo "judge: $(systemctl is-active bacbuddy-judge.socket)"
