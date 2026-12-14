# Runs the whole pipeline. The first run also sets up Python and the packages.
# Usage: .\run.ps1            everything
#        .\run.ps1 fetch      only download new data  (also: build, study)
#        .\run.ps1 -Publish   everything, then push the results to GitHub
param(
    [ValidateSet('all', 'fetch', 'build', 'study')][string]$Step = 'all',
    [switch]$Publish
)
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

$generated = 'exports', 'docs/figures', 'data/openaq', 'data/weather'
if ($Publish) {
    # The cloud run updates these files too. They are rebuilt below, so take GitHub's copy first.
    git checkout --quiet -- $generated
    Assert-Success 'Resetting generated files'
    git pull --quiet --rebase --autostash
    Assert-Success 'Getting the latest version from GitHub'
}

& $python -m pipeline $Step
Assert-Success 'Pipeline'

if ($Publish) {
    git add -- data/live $generated
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        git commit --quiet -m "Refresh data $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
        Assert-Success 'Saving the results'
        git push --quiet
        Assert-Success 'Publishing to GitHub'
    }
    Write-Host 'Done and published. Open powerbi\PuneAQI.pbip and press Refresh (GitHub can take 5 minutes to update).'
} else {
    Write-Host 'Done. Results are in the exports folder. The dashboard reads GitHub: use "Run and Publish.bat" to update it.'
}
