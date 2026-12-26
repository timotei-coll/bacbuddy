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
        rm -rf "$pid"/*.tar "$pid"/index
        date -Is > "$pid/DONE"
        continue
    fi
    [ "$decision" = "approved" ] || continue
    log="$APP/staging/$pid/apply.log"
    # the package holds the whole site at its commit: if the site changed since staging, installing it
    # would undo those changes, so it is refused (the agent stages it again on top of the new version)
    base=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('base',''))" "$pid/meta.json" 2>/dev/null)
    live=$(cat "$APP/LIVE_COMMIT" 2>/dev/null)
    if [ -n "$base" ] && [ -n "$live" ] && [ "$base" != "$live" ]; then
        echo "== $(date -Is) refused: staged on top of $base, the site is now at $live" >> "$log"
        date -Is > "$pid/DONE"; chown -R bacbuddy:bacbuddy "$pid"
        (cd "$APP" && sudo -u bacbuddy "$APP/.venv/bin/python" -m app.review done "$pid" "nepublicat: site-ul s-a schimbat între timp (pachetul trebuie refăcut)" fail) >> "$log" 2>&1 || true
        continue
    fi
    back="$APP/staging/$pid/rollback"
    (
        set -e
        echo "== $(date -Is) installing $pid"
        # what is live now, to put back if the new version does not start
        rm -rf "$back" && mkdir -p "$back/index"
        cp -a "$APP/app" "$APP/static" "$APP/deploy" "$APP/data" "$APP/requirements.txt" "$back/"
        cp -a "$APP"/index/chunks.json "$APP"/index/exam_pages.json "$APP"/index/vectors.npy "$APP"/index/vectors_meta.json "$back/index/"
        [ -d "$APP/index/crops" ] && cp -a "$APP/index/crops" "$back/index/"
        tar -xf "$pid/bacbuddy-deploy.tar" -C "$APP"
        mkdir -p "$APP/index"
        cp "$pid"/index/chunks.json "$pid"/index/exam_pages.json "$pid"/index/vectors.npy "$pid"/index/vectors_meta.json "$APP/index/"
        if [ -f "$pid/crops.tar" ]; then rm -rf "$APP/index/crops" && tar -xf "$pid/crops.tar" -C "$APP/index"; fi
        "$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
        chown -R bacbuddy:bacbuddy "$APP"
        bash "$APP/deploy/judge/install.sh"
        systemctl restart bacbuddy
        ok=""
        for i in $(seq 1 30); do curl -sf http://127.0.0.1:8000/health && ok=1 && break; sleep 2; done
        echo
        [ -n "$ok" ]
    ) >> "$log" 2>&1
    status=$?
    if [ $status -ne 0 ] && [ -d "$back/app" ]; then
        echo "== $(date -Is) install failed: putting the previous version back" >> "$log"
        (
            rm -rf "$APP/app" "$APP/static" "$APP/deploy" "$APP/data"
            cp -a "$back/app" "$back/static" "$back/deploy" "$back/data" "$back/requirements.txt" "$APP/"
            cp -a "$back"/index/*.json "$back"/index/*.npy "$APP/index/"
            [ -d "$back/index/crops" ] && rm -rf "$APP/index/crops" && cp -a "$back/index/crops" "$APP/index/"
            chown -R bacbuddy:bacbuddy "$APP"
            systemctl restart bacbuddy
            for i in $(seq 1 30); do curl -sf http://127.0.0.1:8000/health && break; sleep 2; done; echo
        ) >> "$log" 2>&1
    fi
    [ $status -eq 0 ] && python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('commit',''))" "$pid/meta.json" > "$APP/LIVE_COMMIT"
    rm -rf "$back"
    date -Is > "$pid/DONE"
    chown -R bacbuddy:bacbuddy "$pid"
    if [ $status -eq 0 ]; then result="publicat pe site"; flag=ok; else result="EROARE la instalare"; flag=fail; fi
    (cd "$APP" && sudo -u bacbuddy "$APP/.venv/bin/python" -m app.review done "$pid" "$result" "$flag") >> "$log" 2>&1 || true
done
