# Puts a package of new exam material in the server's waiting room and e-mails the owner.
# Nothing goes live: the site changes only after "Aprob" in the e-mail (app/review.py).
# Usage (from the project folder, on the branch with the new material, everything committed):
#   powershell -File deploy\stage.ps1 -Server root@<server-ip> -Id 2027-01-15 -Summary "modelele 2027 (mate, info)" -Pdfs data\incoming\...\a.pdf,...
param(
    [Parameter(Mandatory = $true)][string]$Server,
    [Parameter(Mandatory = $true)][string]$Id,
    [Parameter(Mandatory = $true)][string]$Summary,
    [Parameter(Mandatory = $true)][string[]]$Pdfs,
    [string]$Report = "staging-report.md",
    [string]$AppDir = "/opt/bacbuddy"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
if ($Id -notmatch '^[a-z0-9-]{6,40}$') { throw "Id must be 6-40 chars: a-z 0-9 -" }
if (git status --porcelain --untracked-files=no) { throw "Commit everything first: the package is the last commit." }
foreach ($f in "index/chunks.json", "index/exam_pages.json", "index/vectors.npy", "index/vectors_meta.json", $Report) {
    if (-not (Test-Path $f)) { throw "Missing $f" }
}
$dest = "$AppDir/staging/$Id"
$tmp = Join-Path $env:TEMP "bacbuddy-stage-$Id"
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$tmp/index", "$tmp/attachments" | Out-Null
git archive --format=tar -o "$tmp/bacbuddy-deploy.tar" HEAD
Copy-Item index/chunks.json, index/exam_pages.json, index/vectors.npy, index/vectors_meta.json "$tmp/index/"
# the archive name is relative: GNU tar (Git Bash) would read "C:" as a remote host
if (Test-Path index/crops) { Push-Location $tmp; tar -cf crops.tar -C (Join-Path $PSScriptRoot "..\index") crops; Pop-Location }
# "-File stage.ps1 -Pdfs a.pdf,b.pdf" passes one string: split it. Math and informatics papers share
# file names (11_2027_model_subiect.pdf), so each attachment is named after its subject folder too.
$Pdfs = @($Pdfs | ForEach-Object { $_ -split "," } | Where-Object { $_ })
foreach ($p in $Pdfs) {
    $item = Get-Item $p
    Copy-Item $item.FullName "$tmp/attachments/$($item.Directory.Name)_$($item.Name)"
}
Copy-Item $Report "$tmp/report.md"
$meta = @{ id = $Id; summary = $Summary; commit = (git rev-parse --short HEAD); branch = (git branch --show-current) } | ConvertTo-Json
[System.IO.File]::WriteAllText("$tmp/meta.json", $meta, (New-Object System.Text.UTF8Encoding $false))

Write-Host "==> Uploading package $Id to the waiting room"
ssh $Server "rm -rf $dest.tmp && mkdir -p $dest.tmp"
scp -q -r "$tmp/*" "${Server}:$dest.tmp/"
ssh $Server "rm -rf $dest && mv $dest.tmp $dest && chown -R bacbuddy:bacbuddy $AppDir/staging && cd $AppDir && sudo -u bacbuddy .venv/bin/python -m app.review send $Id"
if ($LASTEXITCODE -ne 0) { throw "Staging failed on the server (exit $LASTEXITCODE)" }
Remove-Item -Recurse -Force $tmp
Write-Host "==> Package $Id waits for approval (e-mail sent, or mail.eml written if RESEND_API_KEY is not set yet)"
