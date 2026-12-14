# Runs the whole pipeline. The first run also sets up Python and the packages.
# Usage: .\run.ps1            everything
#        .\run.ps1 fetch      only download new data  (also: build, study)
param([ValidateSet('all', 'fetch', 'build', 'study')][string]$Step = 'all')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = '1'

function Assert-Success($What) { if ($LASTEXITCODE -ne 0) { throw "$What failed (exit code $LASTEXITCODE)" } }

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$stamp = Join-Path $PSScriptRoot '.venv\requirements.installed'
if (-not (Test-Path $stamp) -or (Get-Item requirements.txt).LastWriteTime -gt (Get-Item $stamp).LastWriteTime) {
    Write-Host 'Setting up Python packages (first run takes a few minutes)...'
    python -m pip install --user --quiet --disable-pip-version-check uv
    Assert-Success 'Installing uv'
    if (-not (Test-Path $python)) { python -m uv venv --python 3.12 .venv; Assert-Success 'Creating the environment' }
    python -m uv pip install --python $python -r requirements.txt
    Assert-Success 'Installing packages'
    New-Item -ItemType File -Force $stamp | Out-Null
}

& $python -m pipeline $Step
Assert-Success 'Pipeline'
Write-Host 'Done. Open powerbi\PuneAQI.pbip and press Refresh to see the new data.'
