# Send the committed code and the prebuilt search index from this PC to the server, then restart.
# Usage (from the project folder):  powershell -File deploy\deploy.ps1 -Server root@<server-ip>
#
# - Only committed files are sent (git archive HEAD): local-only folders never leave the PC.
# - index/ is built locally (python -m app.ingest) and copied, so the server never has to
#   re-embed everything. The server's .env and stats database are left untouched.
# - Needs SSH key login to the server (see deploy/setup.sh).
param(
    [Parameter(Mandatory = $true)][string]$Server,
    [string]$AppDir = "/opt/bacbuddy"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

foreach ($f in "index/chunks.json", "index/exam_pages.json", "index/vectors.npy", "index/vectors_meta.json") {
    if (-not (Test-Path $f)) { throw "Missing $f - run: python -m app.ingest" }
}
if (git status --porcelain --untracked-files=no) {
    Write-Warning "You have uncommitted changes; only the last commit is deployed."
}

$tar = Join-Path $env:TEMP "bacbuddy-deploy.tar"
git archive --format=tar -o $tar HEAD
$commit = git rev-parse --short=7 HEAD

Write-Host "==> Uploading commit $commit"
scp -q $tar "${Server}:/tmp/bacbuddy-deploy.tar"
scp -q index/chunks.json index/exam_pages.json index/vectors.npy index/vectors_meta.json "${Server}:/tmp/"
Remove-Item $tar
# Images of each exam item cut from the official PDFs (python -m app.pdf_crops), shown next to
# the problems so formulas look exactly like the original.
$crops = Join-Path $env:TEMP "bacbuddy-crops.tar"
if (Test-Path index/crops) {
    tar -cf $crops -C index crops
    scp -q $crops "${Server}:/tmp/bacbuddy-crops.tar"
    Remove-Item $crops
} else { Write-Warning "index/crops missing - run: python -m app.pdf_crops (problems will show without original images)" }

Write-Host "==> Installing on the server"
$remote = @"
set -e
cd $AppDir
tar -xf /tmp/bacbuddy-deploy.tar -C $AppDir && rm /tmp/bacbuddy-deploy.tar
mkdir -p index
mv /tmp/chunks.json /tmp/exam_pages.json /tmp/vectors.npy /tmp/vectors_meta.json index/
if [ -f /tmp/bacbuddy-crops.tar ]; then rm -rf index/crops && tar -xf /tmp/bacbuddy-crops.tar -C index && rm /tmp/bacbuddy-crops.tar; fi
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
chown -R bacbuddy:bacbuddy $AppDir
# The C++ judge for "write the program" problems: a separate locked service (deploy/judge).
bash $AppDir/deploy/judge/install.sh
# Publishes the packages of new exam material approved by e-mail (app/review.py, deploy/approvals).
bash $AppDir/deploy/approvals/install.sh
# The smoke detector: checks the site every 5 minutes and e-mails alerts (app/monitor.py).
bash $AppDir/deploy/monitor/install.sh
# Download the local search model once (about 1 GB) so the first visitor doesn't wait for it.
sudo -u bacbuddy .venv/bin/python -c "from app import embeddings as e; e.enabled() and e.embed_query('test'); print('search model:', e.describe())"
systemctl restart bacbuddy
for i in `$(seq 1 30); do curl -sf http://127.0.0.1:8000/health && break; sleep 2; done
echo
systemctl is-active bacbuddy
# what is live: a package staged on top of another commit is refused at approval (deploy/approvals/apply.sh)
echo $commit > $AppDir/LIVE_COMMIT
rm -f /tmp/bacbuddy-deploy.sh
"@
# Written to a file (LF, no BOM) and run with bash: piping text into ssh from Windows
# PowerShell adds a byte-order mark that breaks the first line.
$script = Join-Path $env:TEMP "bacbuddy-deploy.sh"
[System.IO.File]::WriteAllText($script, ($remote -replace "`r", ""), (New-Object System.Text.UTF8Encoding $false))
scp -q $script "${Server}:/tmp/bacbuddy-deploy.sh"
Remove-Item $script
ssh $Server "bash /tmp/bacbuddy-deploy.sh"
if ($LASTEXITCODE -ne 0) { throw "Deploy failed on the server (exit $LASTEXITCODE)" }
Write-Host "`n==> Deployed $commit"
