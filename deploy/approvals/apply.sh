#!/bin/bash
# Installs the packages of new exam material that the owner approved by e-mail (app/review.py).
# Started as root by bacbuddy-review.path whenever something changes in /opt/bacbuddy/staging.
# Does exactly what deploy.ps1 does on the server, from the files the agent uploaded there.
set -u
APP=/opt/bacbuddy
cd "$APP/staging" 2>/dev/null || exit 0
for dir in */; do
    pid="${dir%/}"
    [ -f "$pid/DECISION" ] || continue
    [ -f "$pid/DONE" ] && continue
    decision=$(cat "$pid/DECISION")
    if [ "$decision" = "rejected" ]; then
        rm -f "$pid"/*.tar "$pid"/*.json.new "$pid"/*.npy
        date -Is > "$pid/DONE"
        continue
    fi
    [ "$decision" = "approved" ] || continue
    log="$APP/staging/$pid/apply.log"
    (
        set -e
        echo "== $(date -Is) installing $pid"
        tar -xf "$pid/bacbuddy-deploy.tar" -C "$APP"
        mkdir -p "$APP/index"
        cp "$pid"/index/chunks.json "$pid"/index/exam_pages.json "$pid"/index/vectors.npy "$pid"/index/vectors_meta.json "$APP/index/"
        if [ -f "$pid/crops.tar" ]; then rm -rf "$APP/index/crops" && tar -xf "$pid/crops.tar" -C "$APP/index"; fi
        "$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
        chown -R bacbuddy:bacbuddy "$APP"
        bash "$APP/deploy/judge/install.sh"
        systemctl restart bacbuddy
        for i in $(seq 1 30); do curl -sf http://127.0.0.1:8000/health && break; sleep 2; done
        echo
        systemctl is-active bacbuddy
    ) >> "$log" 2>&1
    status=$?
    date -Is > "$pid/DONE"
    chown -R bacbuddy:bacbuddy "$pid"
    result=$([ $status -eq 0 ] && echo "publicat pe site" || echo "EROARE la instalare (vezi apply.log)")
    sudo -u bacbuddy "$APP/.venv/bin/python" - "$pid" "$result" <<'EOF' >> "$log" 2>&1 || true
import os, sys
os.chdir("/opt/bacbuddy"); sys.path.insert(0, "/opt/bacbuddy")
from dotenv import load_dotenv; load_dotenv("/opt/bacbuddy/.env")
from app import mailer
pid, result = sys.argv[1], sys.argv[2]
to = os.environ.get("REVIEW_EMAIL", "")
if to:
    print(mailer.send(to, f"BacBuddy · pachetul {pid}: {result}",
                      f"<p>Pachetul <b>{pid}</b>: {result}.</p><p>https://bacbuddy.app</p>",
                      dry_run_dir=f"/opt/bacbuddy/staging/{pid}"))
EOF
done
